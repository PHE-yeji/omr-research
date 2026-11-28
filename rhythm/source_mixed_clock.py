"""Complete source clocks with adjoining hollow/filled bodies and unowned heads.

All three physical streams must independently fill the printed meter and
agree at simultaneous columns. No reference or target counts are consulted.
"""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_mixed_lobes import augment
from source_contested_support import roles
from source_alternating_clock import physical_bars,coupled_rails,VALUES
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from ledger_pitch import read as ledger
from octave_lines import staff_lines
from source_clef_context import build as clefs,at as clef_at
from source_glyph_ownership import read as glyph_ownership
from source_cadenza import key_alter
from source_physical_role_export import empty_model_head
from xml_events import analyze
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def clear_carry_slot(gray,row,rr,staff,u):
    prior=[r for r in rr if r['staff']==row['staff']and r['x']<row['x']-.3*u]
    if not prior:return None
    previous=max(prior,key=lambda r:r['x']);column=[r for r in prior if abs(r['x']-previous['x'])<.4*u];left=max(max(r['x']+r['head']['size'][0]/2+.25*u,r['value']['stem']['x']+.25*u)for r in column);right=row['x']-.55*row['head']['size'][0];x,y=row['head']['center'];xa,xb,ya,yb=round(left),round(right),round(y-1.3*u),round(y+1.3*u)
    if xb-xa<.4*u or min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
    ink=(gray[ya:yb,xa:xb]<130).astype('uint8');removed=[];valid=np.ones_like(ink)
    for col in range(ink.shape[1]):
        for sy in staff_lines(staff,xa+col):
            lo,hi=max(0,round(sy-.12*u)-ya),min(ink.shape[0],round(sy+.12*u)+1-ya)
            if hi>lo:valid[lo:hi,col]=0;removed.append(float(sy))
    # A down stem of the current independently proved head can occupy the
    # right edge of this gap. Mask only its known narrow physical corridor
    # and actual head-to-tip span, never an arbitrary accidental-shaped area.
    ss=row['value']['stem'];lo,hi=sorted([ss['free_y'],ss['head_y']]);sx=ss['x'];a,b=max(0,round(sx-.12*u)-xa),min(ink.shape[1],round(sx+.12*u)+1-xa);c,d=max(0,round(lo)-ya),min(ink.shape[0],round(hi)+1-ya)
    if b>a and d>c:valid[c:d,a:b]=0
    ink*=valid;radius=float(cv2.distanceTransform(ink,cv2.DIST_L2,3).max());fraction=float(ink.sum()/max(1,valid.sum()));visible=float(valid.mean())
    return {'accepted':visible>.4 and fraction<.02 and radius<.1*u,'source_box':[xa,ya,xb-xa,yb-ya],'remaining_ink_fraction':fraction,'remaining_radius':radius,'visible_fraction':visible,'masked_only_actual_current_stem':ss,'minimum_gap_spaces':.4,'previous_source_head':previous['head_id'],'reference_used':False}
def plan(image,primary,tokens,segmentation,unit,cached_seg=None):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();tt=json.loads(Path(tokens).read_text());notes,reject=align(root,tt)
    if reject:raise ValueError('Exact untouched generator token provenance required')
    if len(root.findall('part'))!=1 or root.findtext('part/measure/attributes/staves')!='2':return {'proposals':[],'review':[],'reference_used':False}
    seg=cached_seg or augment(gray,segmentation,unit);evidence=seg.get('mixed_hollow_filled_evidence',[])
    assert seg['mixed_lobe_source_pixels_sha256']==hashlib.sha256(gray.tobytes()).hexdigest(),'Cached physical evidence belongs to another source image'
    if not evidence:return {'proposals':[],'review':[],'reference_used':False,'primary':str(primary),'mixed_lobes':[]}
    context=clefs(gray,seg,tt);assigned,_=assign(notes,seg,[],gray,2,{1:0},written_index);stats,_=analyze(primary);proposals=[];review=[];u=unit
    for mi,m in enumerate(root.findall('part/measure'),1):
        nn=[(i,n)for i,n in enumerate(notes)if n['measure']==mi];aa=[(i,n,assigned[i])for i,n in nn if i in assigned and not assigned[i]['assignment_ambiguous']and not assigned[i].get('reading_order_conflict')]
        if len(nn)<6 or len(aa)<.6*len(nn)or any(n['grace']or n['chord']or n['node'].find('time-modification')is not None for i,n in nn)or m.find('note/rest')is not None:continue
        if any(c.tag not in ['attributes','print','note','backup','forward','barline']for c in m):continue
        sis=sorted({a['staff_index']for i,n,a in aa})
        if len(sis)!=2 or sis[0]%2 or sis[1]!=sis[0]+1:continue
        mid=float(np.mean([a['head']['center'][0]for i,n,a in aa]));bars=physical_bars(gray,seg['staffs'][sis[0]],seg['staffs'][sis[1]],mid,u);xmin=min(a['head']['center'][0]for i,n,a in aa);xmax=max(a['head']['center'][0]for i,n,a in aa);left=[b for b in bars if b['x']<xmin-.4*u];right=[b for b in bars if b['x']>xmax+.4*u]
        if not left or not right:continue
        lb,rb=max(left,key=lambda b:b['x']),min(right,key=lambda b:b['x'])
        mixed=[p for p in evidence if p['staff_index']in sis and lb['x']<p['bodies'][0]['head']['center'][0]<rb['x']]
        if not mixed or any(xmin+.4*u<b['x']<xmax-.4*u for b in bars):continue
        rr=[];unread=[]
        for hid,h in enumerate(seg['heads']):
            x,y=h['center']
            if not lb['x']+.3*u<x<rb['x']-.3*u:continue
            si=min(sis,key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));ys=staff_lines(seg['staffs'][si],x)
            if not ys[0]-4*u<y<ys[-1]+4*u or not .5*u<h['size'][0]<1.9*u:continue
            cp=clef_at(context,si,x)
            if cp is None or cp[0][2]or x<cp[1]['box'][0]+cp[1]['box'][2]+.3*u:continue
            vv=roles(gray,h,seg['staffs'][si],u)
            if len(vv)!=1:
                unread.append({'head_id':hid,'reason':'value_or_role_count_unproved'});continue
            vv=vv[0];geo=ledger(h,seg['staffs'][si],cp[0],gray)
            if geo is None or geo['residual']>.3:unread.append({'head_id':hid,'reason':'pitch_lattice_unproved'});continue
            rr.append({'ordinal':hid,'head_id':hid,'head':h,'x':x,'staff_index':si,'staff':str(si%2+1),'clef':list(cp[0]),'geometry':geo,'step':'CDEFGAB'[geo['index']%7],'octave':geo['index']//7,'value':vv,'type':vv['type'],'dots':vv['dots'],'duration':str(VALUES[vv['type']]*(F(3,2)if vv['dots']else 1))})
        if unread:review.append({'measure':mi,'reason':'unproved_physical_body_inventory','details':unread});continue
        levels=[{r['value']['beam_level']for r in rr if r['staff_index']==si and r['value']['beam_level']>0}for si in sis];common=levels[0]&levels[1]
        if len(common)!=1:review.append({'measure':mi,'reason':'no_unique_shared_subdivision','levels':[list(v)for v in levels]});continue
        level=next(iter(common));fast=[r for r in rr if r['value']['beam_level']==level]
        if len(fast)<4 or any(r['dots']or r['value'].get('flag')for r in fast):continue
        rails,covered=coupled_rails(gray,fast,u)
        if covered!={r['ordinal']for r in fast}:review.append({'measure':mi,'reason':'incomplete_actual_fast_rail_coverage','missing':sorted({r['ordinal']for r in fast}-covered)});continue
        streams=[sorted(fast,key=lambda r:r['x'])]+[sorted([r for r in rr if r not in fast and r['staff_index']==si],key=lambda r:r['x'])for si in sis]
        if any(len(s)<2 or any(b['x']-a['x']<.4*u for a,b in zip(s,s[1:]))for s in streams):review.append({'measure':mi,'reason':'nonsequential_stream_source_columns'});continue
        lengths=[sum((F(r['duration'])for r in s),F(0))for s in streams]
        if len(set(lengths))!=1:review.append({'measure':mi,'reason':'independent_lengths_differ','lengths':list(map(str,lengths))});continue
        times=[t for t in stats['time_changes']if t['measure_index']<=mi and str(t['beats']).isdigit()and str(t['beat_type']).isdigit()]
        if not times or F(int(times[-1]['beats'])*4,int(times[-1]['beat_type']))!=lengths[0]:continue
        for role,s in enumerate(streams):
            cursor=F(0)
            for r in s:r.update(onset=str(cursor),role=role);cursor+=F(r['duration'])
        for s in streams[1:]:
            beamed=[r for r in s if r['value']['beam_level']>0 and not r['value'].get('flag')]
            proof,covered=coupled_rails(gray,beamed,u)
            if covered!={r['ordinal']for r in beamed}:valid=False;break
            rails+=proof
        else:valid=True
        if not valid:review.append({'measure':mi,'reason':'incomplete_independent_slow_rail_coverage'});continue
        anchors=[];valid=True
        for s in streams[1:]:
            for r in s:
                matches=[q for q in fast if abs(q['x']-r['x'])<.9*u]
                if len(matches)!=1 or matches[0]['onset']!=r['onset']:valid=False;break
                anchors.append({'slow_head':r['head_id'],'fast_head':matches[0]['head_id'],'onset':r['onset']})
        if not valid:review.append({'measure':mi,'reason':'independent_source_columns_conflict'});continue
        # Preserve exact owned pitch and written spelling where source agrees.
        byhead=collections.defaultdict(list)
        for i,n,a in aa:byhead[a['head_id']].append(i)
        bound=set();missing=[]
        for r in rr:
            owners=[i for i in byhead[r['head_id']]if(notes[i]['step'],notes[i]['octave'],notes[i]['staff'])==(r['step'],r['octave'],r['staff'])]
            if len(owners)>1:valid=False;break
            if owners:r.update(baseline_ordinal=owners[0],alter=notes[owners[0]]['alter']);bound.add(owners[0])
            else:r['baseline_ordinal']=None;missing.append(r)
        if not valid:continue
        # Unassigned actual heads can still bind uniquely by pitch/type and x;
        # no predicted onset determines source scheduling.
        for r in list(missing):
            options=[(i,n)for i,n in nn if i not in bound and n['staff']==r['staff']and(n['step'],n['octave'])==(r['step'],r['octave'])and n['node'].findtext('type')==r['type']and n['token'].get('image_coordinates')and abs(n['token']['image_coordinates'][0]-r['x'])<1.8*u]
            if len(options)==1:
                i,n=options[0];r.update(baseline_ordinal=i,alter=n['alter']);bound.add(i);missing.remove(r)
        attacks=[{'measure':mi,'heads':[{'head_id':r['head_id'],'center':r['head']['center'],'staff':r['staff']}]}for r in rr];lefts={r['head_id']:lb['x']+.3*u for r in rr};glyphs=glyph_ownership(gray,attacks,u,lefts)
        fifths=[int(k.text)for mm in root.findall('part/measure')[:mi]for k in mm.findall('attributes/key/fifths')];fifths=fifths[-1]if fifths else 0
        for r in missing:
            # A real missing head needs an independently read accidental,
            # or unique earlier same-pitch source carry plus no new glyph.
            prior=sorted([q for q in rr if q['staff']==r['staff']and(q['step'],q['octave'])==(r['step'],r['octave'])and q['x']<r['x']-.4*u],key=lambda q:q['x']);earlier=prior[-1]if prior else None;own=glyphs.get(r['head_id'])
            if own:r.update(alter=own['alter'],source_accidental=own)
            elif earlier and earlier['head_id']in glyphs:
                previous=glyphs[earlier['head_id']]
                if earlier.get('alter')!=previous['alter']:valid=False;break
                clear=clear_carry_slot(gray,r,rr,seg['staffs'][r['staff_index']],u)
                if clear is None or not clear['accepted']:valid=False;review.append({'measure':mi,'reason':'new_accidental_slot_not_proved_empty','head_id':r['head_id'],'proof':clear});break
                r.update(alter=previous['alter'],source_accidental_carry=previous,empty_new_accidental_slot=clear)
            else:valid=False;review.append({'measure':mi,'reason':'missing_head_accidental_not_proved','head_id':r['head_id']});break
        if not valid:continue
        extras=[]
        for i,n in nn:
            if i in bound:continue
            same=[r for r in rr if r['staff']==n['staff']and(r['step'],r['octave'],r['alter'])==(n['step'],n['octave'],n['alter'])and n['token'].get('image_coordinates')and abs(n['token']['image_coordinates'][0]-r['x'])<1.8*u]
            protected=any(c.tag not in ['chord','pitch','duration','voice','type','dot','stem','staff','beam','notations']for c in n['node'])or any(len(q)for q in n['node'].findall('notations'))
            if protected:valid=False;break
            if len(same)==1 and len([s for s in rr if s['head_id']==same[0]['head_id']])==1:
                extras.append({'ordinal':i,'reason':'surplus_same_source_pitch_role','source_head':same[0]['head_id']});continue
            physical=sis[int(n['staff'])-1];empty=empty_model_head(gray,n,n['token'],seg['staffs'][physical],u)
            if empty is None:valid=False;review.append({'measure':mi,'reason':'unassigned_model_note_not_proved_empty','ordinal':i});break
            extras.append({'ordinal':i,'reason':'empty_actual_source_slot','empty_source_proof':empty})
        if not valid:continue
        changes=[r for r in rr if r['baseline_ordinal']is None or any(r[k]!=notes[r['baseline_ordinal']][k]for k in ['onset','duration'])or r['type']!=notes[r['baseline_ordinal']]['node'].findtext('type')]
        if not changes and not extras:continue
        proposals.append({'measure':mi,'source_rows':rr,'source_rests':[],'removed_note_ordinals':[e['ordinal']for e in extras],'removed_proofs':extras,'source_rails':rails,'source_barlines':[lb,rb],'complete_stream_lengths':list(map(str,lengths)),'source_bar_length':str(lengths[0]),'independent_columns':anchors,'mixed_lobe_evidence':mixed,'all_current_baseline_ordinals':[i for i,n in nn],'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in [image,primary,tokens]],'reference_used':False})
    return {'proposals':proposals,'review':review,'primary':str(primary),'mixed_lobes':evidence,'reference_used':False}
