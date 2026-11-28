"""Complete source clock for paired rails crossing a piano grand staff.

The fast rail stream and independent slow streams/rests must EACH derive the
same complete bar length, with all source columns agreeing. No score name,
target bar, target note count, reference, or decoder clock schedules a note.
"""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import align,read_notes
from source_assignment import assign
from repair_octave import written_index
from ledger_pitch import read as ledger
from octave_lines import staff_lines
from source_polyphonic_clock import read_value,WRITTEN
from source_backbone_values import stem
from source_clock import head_ink,replay
from source_rest_values import read as read_rests
from source_continuous_stacks import read as rails
from beam_graph import physical_line
from sloped_stacks import read as stack
from sloped_stacks import refine as refine_short_rails
from source_overlapped_rest import read as overlapped_rest
from xml_events import analyze
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
VALUES={**WRITTEN,'half':F(2),'whole':F(4)}
def source_dots(gray,head,u):
    x,y=head['center'];xa,xb,ya,yb=round(x+.65*u),round(x+2*u),round(y-.9*u),round(y+.9*u);patch=(gray[ya:yb,xa:xb]<130).astype('uint8');_,_,boxes,_=cv2.connectedComponentsWithStats(patch);found=[]
    for xx,yy,w,h,area in boxes[1:]:
        if xx==0 or yy==0 or xx+w>=patch.shape[1]or yy+h>=patch.shape[0]:continue
        if .18*u<w<.55*u and .18*u<h<.55*u and .65<w/h<1.5 and area/(w*h)>.6:found.append([xa+int(xx),ya+int(yy),int(w),int(h)])
    return found if len(found)<=1 else None
def open_value(gray,head,u):
    x,y=head['center'];xa,xb,ya,yb=round(x-.9*u),round(x+.9*u),round(y-.6*u),round(y+.6*u)
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
    raw=(gray[ya:yb,xa:xb]<140).astype('uint8')*255;lx,rx=max(0,round(x-3*u)),min(gray.shape[1],round(x+3*u));wide=(gray[ya:yb,lx:rx]<140).astype('uint8')*255;lines=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((1,round(2*u)),np.uint8));removed=[]
    for yy in range(len(lines)):
        if np.count_nonzero(lines[yy])>2*u:raw[yy]=0;removed.append(ya+yy)
    clean=cv2.morphologyEx(raw,cv2.MORPH_CLOSE,np.ones((max(2,round(.15*u)),1),np.uint8));contours,hierarchy=cv2.findContours(clean,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE);holes=[]
    if hierarchy is not None:
        for i,c in enumerate(contours):
            if hierarchy[0,i,3]<0:continue
            a,b,w,h=cv2.boundingRect(c);area=cv2.contourArea(c);cx,cy=xa+a+w/2,ya+b+h/2
            if area>.18*u*u and .4*u<w<1.6*u and .3*u<h<1.2*u and abs(cx-x)<.3*u and abs(cy-y)<.3*u:holes.append({'area':area,'box':[xa+a,ya+b,w,h]})
    if len(holes)!=1:return None
    stems=[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None]
    if len(stems)!=1:return None
    ss=stems[0];stroke=stack(gray,ss['x'],ss['free_y'],0,u)
    if stroke['count']!=0:return None
    dd=source_dots(gray,head,u)
    if dd is None:return None
    return {'type':'half','dots':len(dd),'dot_boxes':dd,'stem':ss,'up':ss['direction']=='up','beam_level':0,'open_head_proof':{'holes':holes,'long_horizontal_rows_removed':removed,'filled_head_not_assumed':True}}
def value(gray,head,staff,u):
    from source_contested_support import roles
    from source_joined_values import read as joined
    vv=roles(gray,head,staff,u)
    if len(vv)==1:return vv[0]
    if vv:return None
    return joined(gray,head,staff,u)

def physical_bars(gray,upper,lower,x,u):
    top=round(staff_lines(upper,x)[0]);bottom=round(staff_lines(lower,x)[-1]);support=np.mean(gray[top:bottom+1]<150,axis=0);columns=np.flatnonzero(support>.9);runs=[]
    for xx in columns:
        if not runs or xx>runs[-1][-1]+1:runs.append([])
        runs[-1].append(int(xx))
    return [{'x':float(np.mean(r)),'support':float(support[r].max()),'source_box':[r[0],top,len(r),bottom-top+1]}for r in runs if len(r)>=max(1,round(.05*u))]
def coupled_rails(gray,rows,u):
    proofs=[];covered=set()
    for si in sorted({r['staff_index']for r in rows}):
        rr=sorted([r for r in rows if r['staff_index']==si],key=lambda r:r['x'])
        for a,b in zip(rr,rr[1:]):
            va,vb=a['value'],b['value'];sa,sb=va['stem'],vb['stem'];x1,x2=sa['x'],sb['x'];y1,y2=sa['free_y'],sb['free_y']
            if va['up']!=vb['up']or not .7*u<x2-x1<8*u or abs((y2-y1)/(x2-x1))>.5:continue
            line=physical_line((gray<130).astype('uint8')*255,[x1,y1,x2,y2],u)
            if line is None:continue
            beam={**line,'attacks':[{'stem_x':sa['x'],'head_ids':[a['head_id']],'heads':[{'head_id':a['head_id'],'head_center':a['head']['center'],'stem_x':sa['x'],'stem_direction':sa['direction']}]},{'stem_x':sb['x'],'head_ids':[b['head_id']],'heads':[{'head_id':b['head_id'],'head_center':b['head']['center'],'stem_x':sb['x'],'stem_direction':sb['direction']}]}]}
            proof=rails(gray,beam,u)if x2-x1>=2*u else refine_short_rails(gray,beam,u)
            if proof is None or proof['count']!=va['beam_level']or proof['count']!=vb['beam_level']:continue
            covered.update([a['ordinal'],b['ordinal']]);proofs.append({'ordinals':[a['ordinal'],b['ordinal']],'actual_rail':line,'stack':proof})
    return proofs,covered
def plan(image,primary,tokens,segmentation,unit):
    gray=cv2.imread(str(image),0);from source_hollow_centres import refine
    seg=refine(gray,segmentation,unit);root=ET.parse(primary).getroot();tt=json.loads(Path(tokens).read_text());notes,reject=align(root,tt)
    if reject:raise ValueError('Exact untouched generator provenance required')
    if len(root.findall('part'))!=1 or root.findtext('part/measure/attributes/staves')!='2':return {'proposals':[],'review':[],'reference_used':False}
    from source_clef_context import build as clef_context,at as clef_at
    from source_typed_assignment import bind
    context=clef_context(gray,seg,tt);assigned,shared=bind(notes,seg,gray,unit,written_index,context);tagged=replay(tt,[]);rest_tokens=collections.defaultdict(list)
    # The owning generator tags real rest nodes too. Do not guess measure
    # membership by attention x or by a reference measure number.
    for mi,m in enumerate(tagged.findall('part/measure'),1):
        for n in m.findall('note'):
            if n.find('rest')is None:continue
            key=n.get('omr-clock-token')
            if key is None:rest_tokens[mi].append(None);continue
            pi,ti=map(int,key.split(':'));rest_tokens[mi].append((ti,tt[pi-1][ti]))
    stats,_=analyze(primary);proposals=[];review=[]
    for mi,m in enumerate(root.findall('part/measure'),1):
        nn=[(i,n)for i,n in enumerate(notes)if n['measure']==mi]
        if len(nn)<6 or any(n['grace']or n['node'].find('time-modification')is not None for i,n in nn):continue
        if m.find('direction')is not None:continue
        paired=[p for p in shared if all(notes[i]['measure']==mi for i in p['existing_note_ordinals'])]
        if not paired:continue
        aa=[assigned.get(i)for i,n in nn]
        if any(a is None or a['assignment_ambiguous']or a.get('reading_order_conflict')for a in aa):continue
        duplicates=[(hid,[i for(i,n),a in zip(nn,aa)if a['head_id']==hid])for hid in {a['head_id']for a in aa}if sum(a['head_id']==hid for a in aa)>1]
        if any(not any(p['head_id']==hid and set(p['existing_note_ordinals'])==set(owners)for p in paired)for hid,owners in duplicates):continue
        sis=sorted({a['staff_index']for a in aa})
        if len(sis)!=2 or sis[0]%2 or sis[1]!=sis[0]+1:continue
        mid=float(np.mean([a['head']['center'][0]for a in aa]));u=unit;bars=physical_bars(gray,seg['staffs'][sis[0]],seg['staffs'][sis[1]],mid,u);xmin=min(a['head']['center'][0]for a in aa);xmax=max(a['head']['center'][0]for a in aa);left=[b for b in bars if b['x']<xmin-.4*u];right=[b for b in bars if b['x']>xmax+.4*u]
        if not left or not right:continue
        lb,rb=max(left,key=lambda b:b['x']),min(right,key=lambda b:b['x'])
        if any(xmin+.4*u<b['x']<xmax-.4*u for b in bars):continue
        rr=[];valid=True
        for(i,n),a in zip(nn,aa):
            h=a['head'];actual=clef_at(context,a['staff_index'],h['center'][0])
            if actual is None or tuple(n['clef'])!=tuple(actual[0]):valid=False;break
            geo=ledger(h,seg['staffs'][a['staff_index']],actual[0],gray)
            if a.get('typed_shared_body'):
                from source_contested_support import roles as source_roles
                possible=[r for r in source_roles(gray,h,seg['staffs'][a['staff_index']],u)if(r['type'],r['dots'])==(n['node'].findtext('type'),len(n['node'].findall('dot')))]
                vv=possible[0]if len(possible)==1 else None
            else:vv=value(gray,h,seg['staffs'][a['staff_index']],u)
            if geo is None or geo['residual']>.3 or geo['index']!=n['octave']*7+'CDEFGAB'.index(n['step'])or vv is None:valid=False;break
            duration=VALUES[vv['type']]*(F(3,2)if vv['dots']else 1);rr.append({'ordinal':i,'token_index':n['token']['token_index'],'x':h['center'][0],'head':h,'head_id':a['head_id'],'staff_index':a['staff_index'],'staff':n['staff'],'value':vv,'type':vv['type'],'dots':vv['dots'],'duration':str(duration),'geometry':geo,'source_note':{k:n[k]for k in ['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']}})
        if not valid:continue
        levels=[{r['value']['beam_level']for r in rr if r['staff_index']==si and r['value']['beam_level']>0}for si in sis];common=levels[0]&levels[1]
        if len(common)!=1:continue
        level=next(iter(common));fast=[r for r in rr if r['value']['beam_level']==level]
        if len(fast)<4 or any(r['dots']for r in fast):continue
        proofs,covered=coupled_rails(gray,[r for r in fast if not r['value'].get('flag')],u)
        covered.update(r['ordinal']for r in fast if r['value'].get('flag',{}).get('accepted'))
        if covered!={r['ordinal']for r in fast}:review.append({'measure':mi,'reason':'incomplete_actual_fast_rail_coverage'});continue
        # Every independent segmented note body inside this source bar must
        # have exactly one model owner. Never omit an unowned actual head.
        owned={r['head_id']for r in rr};unowned=[]
        for hid,h in enumerate(seg['heads']):
            hx,hy=h['center']
            if hid in owned or not lb['x']+.3*u<hx<rb['x']-.3*u:continue
            if any(np.hypot(hx-r['head']['center'][0],hy-r['head']['center'][1])<.55*u for r in rr):continue
            si=min(sis,key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],hx))-hy));ys=staff_lines(seg['staffs'][si],hx)
            if not ys[0]-4*u<hy<ys[-1]+4*u or not .5*u<h['size'][0]<1.8*u:continue
            if value(gray,h,seg['staffs'][si],u)is not None:unowned.append(hid)
        if unowned:review.append({'measure':mi,'reason':'unowned_actual_source_note_bodies','heads':unowned});continue
        rests=[];omitted_rests=[];valid=True;proof_notes=[{'head':r['head'],'stem':r['value']['stem']}for r in rr]
        if any(t is None for t in rest_tokens[mi]):continue
        for ti,t in rest_tokens[mi]:
            point=t.get('image_coordinates')
            if point is None:valid=False;break
            from source_local_rest import read as local_rest,absence as absent_rest
            physical=sis[1]if t['position'].startswith('lower')else sis[0]
            if t['rhythm'].startswith('note') and t['pitch']=='_':
                evidence=local_rest(gray,point,u)
                blank=absent_rest(gray,point,seg['staffs'][physical],u)
                if evidence['candidates']or blank is None or not blank['accepted']:valid=False;break
                omitted_rests.append({'token_index':ti,'token':t,'source_absence':evidence,'independently_blank_region':blank,'only_after_complete_independent_clocks':True})
                continue
            physical=sis[1]if t['position'].startswith('lower')else sis[0];ys=staff_lines(seg['staffs'][physical],point[0]);candidates=[v for v in read_rests(gray,[lb['x']+.2*u,ys[0]-3*u,rb['x']-.2*u,ys[-1]+3*u],u)if v['accepted']and abs(v['box'][0]+v['box'][2]/2-point[0])<1.5*u]
            if len(candidates)==1:proof=candidates[0]
            elif not candidates:
                local=local_rest(gray,point,u)
                if local['accepted']:
                    proof=local['candidates'][0]
                    box=proof['box'];rests.append({'rest':True,'token_index':ti,'x':box[0]+box[2]/2,'staff_index':physical,'staff':'2'if physical==sis[1]else'1','type':proof['kind'],'dots':0,'duration':str(VALUES[proof['kind']]),'proof':proof})
                    continue
                proof=overlapped_rest(gray,point,u,proof_notes)
                if not proof.get('accepted'):valid=False;break
            else:valid=False;break
            box=proof['box'];rests.append({'rest':True,'token_index':ti,'x':box[0]+box[2]/2,'staff_index':physical,'staff':'2'if physical==sis[1]else'1','type':proof['kind'],'dots':0,'duration':str(VALUES[proof['kind']]),'proof':proof})
        if not valid:review.append({'measure':mi,'reason':'source_rest_not_independently_proved'});continue
        streams=[sorted(fast,key=lambda r:r['x'])]+[sorted([r for r in rr if r not in fast and r['staff_index']==si]+[r for r in rests if r['staff_index']==si],key=lambda r:r['x'])for si in sis]
        if any(len(s)<2 or any(b['x']-a['x']<.4*u for a,b in zip(s,s[1:]))for s in streams):continue
        lengths=[sum((F(r['duration'])for r in s),F(0))for s in streams]
        if len(set(lengths))!=1 or lengths[0]<=0:
            review.append({'measure':mi,'reason':'source_independent_stream_lengths_differ','lengths':list(map(str,lengths)),'streams':[[{'x':r['x'],'type':r['type'],'duration':r['duration'],'ordinal':r.get('ordinal'),'rest':r.get('rest',False),'token':r['token_index']}for r in s]for s in streams]});continue
        # The two slow physical parts independently establish the same
        # complete length as the fast cross-staff stream. No decoder waits.
        for role,s in enumerate(streams):
            cursor=F(0)
            for r in s:r.update(onset=str(cursor),role=role);cursor+=F(r['duration'])
        anchors=[];valid=True
        for role,s in enumerate(streams[1:],1):
            for r in s:
                matches=[v for v in fast if abs(v['x']-r['x'])<.9*u]
                if len(matches)!=1 or matches[0]['onset']!=r['onset']:valid=False;break
                anchors.append({'slow_role':role,'slow_ordinal':r.get('ordinal'),'rest_token':r.get('token_index')if r.get('rest')else None,'fast_ordinal':matches[0]['ordinal'],'source_dx_spaces':abs(matches[0]['x']-r['x'])/u,'onset':r['onset']})
            if not valid:break
        if not valid:review.append({'measure':mi,'reason':'independent_source_columns_conflict'});continue
        times=[v for v in stats['time_changes']if v['measure_index']<=mi and str(v['beats']).isdigit()and str(v['beat_type']).isdigit()]
        if not times or F(int(times[-1]['beats'])*4,int(times[-1]['beat_type']))!=lengths[0]:continue
        changed=[r for r in rr if (r['onset'],r['duration'],r['type'],r['dots'])!=(r['source_note']['onset'],r['source_note']['duration'],notes[r['ordinal']]['node'].findtext('type'),len(notes[r['ordinal']]['node'].findall('dot')))]
        if not changed:continue
        if not paired:continue
        clef_events=[];valid=True
        for j,child in enumerate(m):
            if child.tag!='attributes':continue
            midbar=any(p.tag in ['note','backup','forward']for p in list(m)[:j])
            if not midbar:continue
            if any(c.tag!='clef'for c in child):valid=False;break
            onsets=[];clef_proofs=[]
            for clef in child.findall('clef'):
                staff=clef.get('number','1');si=sis[int(staff)-1];wanted=(clef.findtext('sign'),int(clef.findtext('line','2')),int(clef.findtext('clef-octave-change','0')))
                contexts=context['by_staff'].get(si,context['by_staff'].get(str(si),[]))
                options=[r for r in contexts if r['accepted']and(r['sign'],r['line'],r['octave_change'])==wanted and lb['x']<r['source_x']<rb['x']]
                if len(options)!=1:valid=False;break
                cp=options[0];following=[r for r in rr if r['staff']==staff and r['x']>cp['box'][0]+cp['box'][2]+.2*u]
                if not following:valid=False;break
                first=min(following,key=lambda r:r['x']);onsets.append(first['onset']);clef_proofs.append(cp)
            if not valid or len(set(onsets))!=1:valid=False;break
            clef_events.append({'onset':onsets[0],'xml':ET.tostring(child,encoding='unicode'),'proofs':clef_proofs})
        if not valid:review.append({'measure':mi,'reason':'midbar_actual_clef_schedule_unproved'});continue
        for r in rr:r.update(baseline_ordinal=r['ordinal'],new_source_role=False)
        proposals.append({'measure':mi,'source_bar_length':str(lengths[0]),'source_staff_pair':sis,'source_barlines':[lb,rb],'source_rows':rr,'source_rests':rests,'complete_stream_lengths':list(map(str,lengths)),'source_rails':proofs,'independent_columns':anchors,'changed_note_ordinals':[r['ordinal']for r in changed],'omitted_generator_rests':omitted_rests,'paired_existing_roles':paired,'source_clef_events':clef_events,'hollow_seed_refinements':seg.get('hollow_seed_refinements',[]),'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in [Path(image),Path(primary),Path(tokens)]],'reference_used':False})
    return {'proposals':proposals,'review':review,'reference_used':False,'primary':str(primary),'source_image':str(image),'note_identity_is_exact_baseline_provenance':True}
