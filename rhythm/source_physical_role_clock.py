"""Recover measured physical roles from actual beams, stems and source columns.

Experimental source plan. It does not authorize discarding unmatched model
notes or expressions; those are explicit unresolved inventory decisions.
"""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'accidental-cnn'),str(ROOT.parent/'optimal-omr/scripts')]
import cv2,numpy as np
from source_physical_role_geometry import geometry
from score_mapping import align
from source_assignment import assign,head_spans
from repair_octave import written_index
from ledger_pitch import read as ledger
from source_clock import head_ink
from source_continuous_stacks import read as rails
from source_polyphonic_clock import read_value,WRITTEN
from source_cadenza import key_alter
from tuplet_digits import detect as digits
from glyph_reader import GlyphReader
from xml_events import analyze
from octave_lines import staff_lines

def clear_narrow_slot(gray,row,previous,staff,u):
    """Read a genuinely blank gap bounded by two independently proved heads."""
    head=row['head'];x,y=head['center'];q=previous['head'];sx=previous['value']['stem']['x'];left=max(q['center'][0]+q['size'][0]/2+.2*u,sx+.2*u);right=x-.7*head['size'][0]-.1*u
    xa,xb,ya,yb=round(left),round(right),round(y-1.7*u),round(y+1.7*u)
    if xb-xa<.55*u or min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
    patch=(gray[ya:yb,xa:xb]<130).astype('uint8');removed=[]
    for sy in staff_lines(staff,x):
        a=max(0,round(sy-.35*u));b=min(gray.shape[0],round(sy+.35*u)+1);lx=max(0,round(x-5*u));rx=min(gray.shape[1],round(x+5*u));profile=np.sum(gray[a:b,lx:rx]<110,axis=1)
        if not profile.size or profile.max()<6*u:return None
        hits=np.flatnonzero(profile>=profile.max()*.85)
        if hits[-1]-hits[0]>.3*u:return None
        actual=float(a+hits.mean());lo=max(0,round(actual-.12*u)-ya);hi=min(patch.shape[0],round(actual+.12*u)+1-ya)
        if hi>lo:patch[lo:hi]=0
        removed.append(actual)
    _,_,boxes,_=cv2.connectedComponentsWithStats(patch);foreground=int(patch.sum())
    accepted=not (foreground>.008*patch.size or any(area>.04*u*u or w>.3*u or h>.25*u for xx,yy,w,h,area in boxes[1:]))
    return {'accepted':accepted,'source_box':[xa,ya,xb-xa,yb-ya],'source_staff_rows_removed':removed,'remaining_ink_pixels':foreground,'left_bounded_by_independent_previous_head_and_stem':True,'right_bounded_by_current_head':True,'minimum_gap_spaces':.55,'source_only':True}

def plan(image,primary,tokens,segmentation,beams,spans,glyph_model,cached=None):
    data=cached or geometry(image,segmentation,beams['unit']);gray=data['gray'];seg=data['segmentation'];fresh=data['beams'];u=fresh['unit'];root=ET.parse(primary).getroot();notes,reject=align(root,json.loads(Path(tokens).read_text()))
    if reject:raise ValueError('Exact original provenance required')
    assigned,_=assign(notes,seg,spans,gray,2,{1:0},written_index);owned=collections.defaultdict(list)
    for i,a in assigned.items():
        if not a['assignment_ambiguous']and not a.get('reading_order_conflict'):owned[a['head_id']].append(i)
    groups=[];review=[]
    for beam in fresh['beams']:
        beam=copy.deepcopy(beam)
        for attack in beam['attacks']:
            kept=[]
            for contact in attack['heads']:
                head=seg['heads'][contact['head_id']];x,y=head['center'];si=min(range(len(seg['staffs'])),key=lambda k:abs(np.mean(staff_lines(seg['staffs'][k],x))-y));vp=read_value(gray,head,seg['staffs'][si],u)
                if vp is not None and vp['type']=='quarter'and vp['beam_level']==0 and vp['up']!=(contact['stem_direction']=='up'):continue
                kept.append(contact)
            attack['heads']=kept;attack['head_ids']=[h['head_id']for h in kept]
        beam['attacks']=[a for a in beam['attacks']if a['head_ids']];beam['attack_count']=len(beam['attacks'])
        aa=sorted(beam['attacks'],key=lambda a:a['stem_x']);ids=[a['head_ids'][0]for a in aa if len(a['head_ids'])==1]
        if len(aa)<3 or len(ids)!=len(aa)or len(ids)!=len(set(ids)):continue
        votes=collections.Counter((notes[i]['part'],notes[i]['measure'],notes[i]['staff'],notes[i]['voice'],assigned[i]['staff_index'],notes[i]['clef'])for h in ids for i in owned[h])
        if not votes or len(votes)!=1 or next(iter(votes.values()))<2:continue
        ctx=next(iter(votes));proof=rails(gray,beam,u)
        if proof is None or proof['count']not in [1,2,3,4]:continue
        rr=[];valid=True
        for a,h in zip(aa,ids):
            head=seg['heads'][h];geo=ledger(head,seg['staffs'][ctx[4]],ctx[5],gray)
            if geo is None or geo['residual']>.25 or not head_ink(gray,{'head':head},u)['accepted']or head_spans(head['center'],ctx[4],spans):valid=False;break
            vp=read_value(gray,head,seg['staffs'][ctx[4]],u)
            if vp is None or vp['dots']:valid=False;break
            level=proof['count'];kind={1:'eighth',2:'16th',3:'32nd',4:'64th'}[level]
            if vp['type']!=kind and not (a is aa[-1]and vp['type']=='quarter'and vp['beam_level']==0):valid=False;break
            owners=owned[h]
            if len(owners)>1:valid=False;break
            ordinal=owners[0]if owners else None;pitch=['CDEFGAB'[geo['index']%7],geo['index']//7]
            if ordinal is not None and [notes[ordinal]['step'],notes[ordinal]['octave']]!=pitch:valid=False;break
            rr.append({'head_id':h,'head':head,'ordinal':ordinal,'x':head['center'][0],'type':kind,'dots':0,'geometry':geo,'value':vp,'staff':ctx[2],'source_role':ctx[3],'staff_index':ctx[4],'step':pitch[0],'octave':pitch[1]})
        if not valid:continue
        mid=(beam['x_start']+beam['x_end'])/2;outer=(min if aa[0]['heads'][0]['stem_direction']=='up'else max)(proof['actual_rails'],key=lambda r:r['slope']*mid+r['intercept']);bb=copy.deepcopy(beam);bb.update(slope=outer['slope'],intercept=outer['intercept']);dd=[d for d in digits(gray,{'beams':[bb],'unit':u})if d['classification'].get('accepted')]
        if len(dd)>1 or dd and dd[0]['classification']['value']!=len(rr):continue
        groups.append({'context':ctx,'rows':rr,'digit':dd[0]if dd else None,'proof':proof,'beam':bb,'written':str(WRITTEN[rr[0]['type']]),'ratio':None})
    groups=[g for g in groups if not any(g['context']==q['context']and {r['head_id']for r in g['rows']}<{r['head_id']for r in q['rows']}for q in groups)]
    groups=list({tuple(r['head_id']for r in g['rows']):g for g in groups}.values());stats,_=analyze(primary);proposals=[];reader=None
    for mi,m in enumerate(root.findall('part/measure'),1):
        gg=[g for g in groups if g['context'][1]==mi]
        if not gg or not any(g['digit']for g in gg):continue
        nn=[(i,n)for i,n in enumerate(notes)if n['measure']==mi];ids=[r['head_id']for g in gg for r in g['rows']]
        if len(ids)!=len(set(ids))or m.findall('note/rest')or any(n['grace']or n['chord']for i,n in nn):continue
        # Model polyphony is evidence to inspect, not a physical role clock.
        bare=[];covered={r['ordinal']for g in gg for r in g['rows']if r['ordinal']is not None};valid=True
        for i,n in nn:
            if i in covered:continue
            a=assigned.get(i)
            if a is None or a['assignment_ambiguous']or a.get('reading_order_conflict'):continue
            if a['head_id']in ids:continue
            vp=read_value(gray,a['head'],seg['staffs'][a['staff_index']],u)
            if vp is None or vp['type']!='quarter'or vp['beam_level']!=0 or vp.get('flag'):continue
            geo=ledger(a['head'],seg['staffs'][a['staff_index']],n['clef'],gray)
            if geo is None or geo['residual']>.25 or [n['step'],n['octave']]!=['CDEFGAB'[geo['index']%7],geo['index']//7]or head_spans(a['head']['center'],a['staff_index'],spans):valid=False;break
            bare.append({'head_id':a['head_id'],'head':a['head'],'ordinal':i,'x':a['head']['center'][0],'type':vp['type'],'dots':vp['dots'],'geometry':geo,'value':vp,'staff':n['staff'],'source_role':n['voice'],'staff_index':a['staff_index'],'step':n['step'],'octave':n['octave']});covered.add(i)
        if not valid:continue
        times=[t for t in stats['time_changes']if t['measure_index']<=mi and str(t['beats']).isdigit()and str(t['beat_type']).isdigit()]
        if not times:continue
        meter=F(int(times[-1]['beats'])*4,int(times[-1]['beat_type']));streams=collections.defaultdict(list)
        for g in gg:streams[(g['context'][2],g['context'][3])].append(g)
        for r in bare:streams[(r['staff'],r['source_role'])].append({'rows':[r],'digit':None,'written':str(WRITTEN[r['type']]*(F(3,2)if r['dots']else 1)),'ratio':None,'bare_source_role':True})
        for stream in streams.values():stream.sort(key=lambda g:g['rows'][0]['x'])
        anchors=[];done=[]
        clock_failure=None
        for ctx,stream in streams.items():
            if any(g['digit']for g in stream):continue
            total=sum((F(g['written'])*len(g['rows'])for g in stream),F(0))
            if total!=meter:continue
            cursor=F(0)
            for g in stream:
                g.update(start=str(cursor),duration=g['written']);anchors.extend((r['x'],cursor+j*F(g['written']),ctx)for j,r in enumerate(g['rows']));cursor+=len(g['rows'])*F(g['written']);done.append(g)
        if not anchors:review.append({'measure':mi,'reason':'no_complete_independent_source_role'});continue
        for ctx,stream in streams.items():
            if all(g in done for g in stream):continue
            cursor=F(0)
            for j,g in enumerate(stream):
                starts={t for x,t,other in anchors if other[0]!=ctx[0]and abs(x-g['rows'][0]['x'])<.4*u}
                if starts!={cursor}:valid=False;clock_failure={'context':ctx,'expected_start':str(cursor),'actual_columns':list(map(str,starts)),'head':g['rows'][0]['head_id'],'source_x':g['rows'][0]['x'],'groups':[{'x':v['rows'][0]['x'],'count':len(v['rows']),'written':v['written'],'digit':None if not v['digit']else v['digit']['classification']['value']}for v in stream]};break
                if g['digit']:
                    ends={meter}if j==len(stream)-1 else{t for x,t,other in anchors if other[0]!=ctx[0]and abs(x-stream[j+1]['rows'][0]['x'])<.4*u}
                    if len(ends)!=1:valid=False;break
                    end=next(iter(ends));count=g['digit']['classification']['value'];normal=(end-cursor)/F(g['written']);duration=(end-cursor)/count
                    if normal.denominator!=1 or not 1<=normal<=16 or duration<=0 or normal==count:valid=False;break
                    g['ratio']=[count,int(normal)];g['source_interval']=[str(cursor),str(end)]
                else:duration=F(g['written'])
                g.update(start=str(cursor),duration=str(duration));done.append(g);cursor+=duration*len(g['rows'])
            # An independently printed held role may finish before the bar;
            # its silence is not converted into a fabricated rest or hold.
            if not valid or cursor>meter:valid=False;break
        if not valid:review.append({'measure':mi,'reason':'source_role_columns_conflict','detail':clock_failure});continue
        keychanges=[int(k.text)for mm in root.findall('part/measure')[:mi]for k in mm.findall('attributes/key/fifths')];fifths=keychanges[-1]if keychanges else 0;allrows=[r for g in done for r in g['rows']]
        # A badly located vertical attention point or wrong decoder pitch
        # must not hide a uniquely aligned real role in the same stream.
        bound={r['ordinal']for r in allrows if r['ordinal']is not None}
        for r in allrows:
            if r['ordinal']is not None:continue
            choices=[(i,n)for i,n in nn if i not in bound and n['staff']==r['staff']and n['voice']==r['source_role']and n['token'].get('image_coordinates')and abs(n['token']['image_coordinates'][0]-r['x'])<1.8*u]
            if len(choices)==1:
                i,n=choices[0];other=[q for q in allrows if q['ordinal']is None and q['staff']==r['staff']and q['source_role']==r['source_role']and abs(n['token']['image_coordinates'][0]-q['x'])<1.8*u]
                if len(other)==1:r.update(ordinal=i,source_x_only_binding=True,original_model_pitch=[n['step'],n['alter'],n['octave']]);bound.add(i)
        for g in done:
            for j,r in enumerate(g['rows']):
                r.update(onset=str(F(g['start'])+j*F(g['duration'])),duration=g['duration'],ratio=g['ratio'])
                if r['ordinal']is not None and [notes[r['ordinal']]['step'],notes[r['ordinal']]['octave']]==[r['step'],r['octave']]:r['alter']=notes[r['ordinal']]['alter'];continue
                # Recover missing source roles only from actual head geometry
                # and freshly read glyph windows, with carry conflicts vetoed.
                if reader is None:reader=GlyphReader(glyph_model)
                prior=[q for q in allrows if q['staff']==r['staff']and q['x']<r['x']-.4*u];left=max((q['head']['center'][0]+q['head']['size'][0]/2+.1*u for q in prior),default=r['x']-3*u)
                glyph=reader.read(gray,[r['head']],u,{0:left})[0];alt=key_alter(r['step'],fifths);carries=[n for i,n in nn if n['staff']==r['staff']and n['step']==r['step']and n['octave']==r['octave']and n['alter']!=alt]
                previous=max(prior,key=lambda q:q['x'])if prior else None;empty=clear_narrow_slot(gray,r,previous,seg['staffs'][r['staff_index']],u)if previous else None
                if (empty is not None and not empty['accepted'])or (glyph['kind']!='none'and not(glyph['kind']=='unknown'and empty is not None and empty['accepted']))or carries:valid=False;review.append({'measure':mi,'reason':'unproved_missing_head_accidental','head':r['head_id'],'glyph':glyph,'independent_slot':empty,'carry_conflicts':len(carries)});break
                r.update(alter=alt,missing_head_glyph=glyph,independent_empty_slot=empty)
            if not valid:break
        if not valid:continue
        unmatched=[{'ordinal':i,**{k:n[k]for k in ['staff','voice','onset','duration','step','alter','octave']},'source_point':n['token'].get('image_coordinates')}for i,n in nn if i not in {r['ordinal']for r in allrows}]
        proposals.append({'part':1,'measure':mi,'meter':str(meter),'groups':done,'source_notes':allrows,'unmatched_baseline_roles':unmatched,'baseline_notes':len(nn),'source_roles':len(allrows),'source_inventory_complete_certified':False,'reference_used':False,'decoder_time_used_for_schedule':False,'automatic_unmatched_model_note_deletion_approved':False})
    return {'proposals':proposals,'review':review,'primary':str(primary),'reference_used':False,'source_inputs':[{'path':str(path),'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest()}for path in [image,primary,tokens,glyph_model]],'opposite_lobe_evidence':seg.get('opposite_lobe_evidence',[]),'source_geometry':{'segmentation':seg,'beams':fresh}}
