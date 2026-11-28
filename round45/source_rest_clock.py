"""Guarded source counterstem clocks with complete one-to-one physical ownership.

All role directions compete. No score name, bar number, note count, reference
pitch list or decoder onsets determine the recovered physical clocks.
"""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import align
from source_temporal_notes import read as temporal,clef_events as timed_clefs
from source_assignment import assign
from repair_octave import written_index
from ledger_pitch import read as ledger
from octave_lines import staff_lines
from source_small_clef_context import build as source_clefs,at as clef_at
from source_quantized_clock import value
from source_paired_clock import physical_bars,coupled_rails
from source_restful_partition import enumerate_partitions
from source_actual_rests import read as read_actual_rests,events as rest_events,bind as bind_rests,FIELDS as REST_FIELDS
from source_clock import replay
from source_proved_rest_absence import read as prove_rest_absence
from source_continuous_stacks import read as trace_rails
from beam_graph import physical_line
from source_secondary_hook import read as hook
from source_legacy_header_key import read as header_key
from source_legacy_sign_exclusion import read as exclude_sign
from source_legacy_glyph_ownership import read as source_signs
from xml_events import analyze
from normalize_musicxml import key_alter
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
IDENTITY=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']
def unique_matching(options):
    solutions=[]
    def visit(todo,used,chosen):
        if len(solutions)>1:return
        if not todo:solutions.append(dict(chosen));return
        i=min(todo,key=lambda k:len(set(options[k])-used))
        for hid in sorted(set(options[i])-used):visit(todo-{i},used|{hid},{**chosen,i:hid})
    visit(set(options),set(),{});return solutions[0]if len(solutions)==1 else None

def plan(image,primary,tokens,segmentation,unit,candidate):
    image,primary,tokens,candidate=map(Path,[image,primary,tokens,candidate]);gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();tt=json.loads(Path(tokens).read_text());base,reject=align(root,tt)
    if reject or any(n['alignment']!='verified_generator_replay'for n in base):return {'proposals':[],'review':[{'reason':'source_generator_provenance_not_exact'}],'reference_used':False}
    if len(root.findall('part'))!=1 or root.findtext('part/measure/attributes/staves')!='2':return {'proposals':[],'review':[],'reference_used':False}
    # Preserve the replay's exact token identity, using musical-time clefs only.
    current_root=ET.parse(candidate).getroot()
    if len(current_root.findall('part'))!=1 or len(current_root.findall('part/measure'))!=len(root.findall('part/measure')):return {'proposals':[],'review':[{'reason':'candidate_part_or_measure_inventory_changed'}],'reference_used':False}
    try:baseline_temporal=temporal(root);current=temporal(current_root)
    except ValueError as e:
        if str(e)!='Conflicting simultaneous physical clef events':raise
        return {'proposals':[],'review':[{'reason':'contradictory_timed_clef_context','detail':str(e)}],'reference_used':False}
    for n,t in zip(base,baseline_temporal):n['clef']=t['clef']
    seg=copy.deepcopy(segmentation);context=source_clefs(gray,seg,tt);assigned,assignment_context=assign(base,seg,[],gray,2,{1:0},written_index);by_node={id(n['node']):i for i,n in enumerate(current)};stats,_=analyze(candidate);proposals=[];review=[];value_cache={};key_cache={};current_clefs=timed_clefs(current_root)
    if len(current_root.findall('part'))!=1:return {'proposals':[],'review':[],'reference_used':False}
    def read_value(hid,si):
        if(hid,si)not in value_cache:value_cache[hid,si]=value(gray,seg['heads'][hid],seg['staffs'][si],unit)
        return value_cache[hid,si]
    original_rests=rest_events(root);tagged_rests=rest_events(replay(tt,[]));current_rests=rest_events(current_root)
    for mi,m in enumerate(root.findall('part/measure'),1):
        nn=[(i,n)for i,n in enumerate(base)if n['measure']==mi];cm=current_root.findall('part/measure')[mi-1];cc=[n for n in current if n['measure']==mi]
        if len(nn)<6 or len(nn)!=len(cc):continue
        if any(n['grace']or n['chord']or n['node'].find('time-modification')is not None for i,n in nn)or any(n['grace']or n['chord']or n['node'].find('time-modification')is not None for n in cc):continue
        if any(c.tag not in ['attributes','print','note','backup','forward','barline']for c in cm):continue
        voices={n['voice']for i,n in nn};mapping={};valid=True
        fields=[k for k in IDENTITY if k!='staff'];signature=lambda n:tuple(n[k]for k in fields)+(n['node'].findtext('type'),len(n['node'].findall('dot')))
        for voice in voices:
            aa=[(i,n)for i,n in nn if n['voice']==voice];bb=[n for n in cc if n['voice']==voice]
            if len(aa)!=len(bb)or[signature(n)for i,n in aa]!=[signature(n)for n in bb]:valid=False;break
            for(i,n),b in zip(aa,bb):mapping[i]=b
        if not valid:continue
        owned=[assigned[i]for i,n in nn if i in assigned]
        if not owned or any(a['assignment_ambiguous']or a.get('reading_order_conflict')for a in owned):continue
        sis=sorted({a['staff_index']for a in owned})
        if len(sis)!=2 or sis[0]%2 or sis[1]!=sis[0]+1:continue
        xmin=min(a['head']['center'][0]for a in owned);xmax=max(a['head']['center'][0]for a in owned);bars=physical_bars(gray,seg['staffs'][sis[0]],seg['staffs'][sis[1]],(xmin+xmax)/2,unit);left=[b for b in bars if b['x']<xmin-.4*unit];right=[b for b in bars if b['x']>xmax+.4*unit]
        if not left or not right:continue
        lb,rb=max(left,key=lambda b:b['x']),min(right,key=lambda b:b['x'])
        if any(xmin+.4*unit<b['x']<xmax-.4*unit for b in bars):continue
        rows=[]
        for hid,h in enumerate(seg['heads']):
            hx,hy=h['center']
            if not lb['x']+.3*unit<hx<rb['x']-.3*unit:continue
            si=min(sis,key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],hx))-hy));ys=staff_lines(seg['staffs'][si],hx)
            if not ys[0]-5*unit<hy<ys[-1]+5*unit:continue
            cp=clef_at(context,si,hx)
            if cp is None:valid=False;break
            vv=read_value(hid,si)
            if vv is None:continue
            geo=ledger(h,seg['staffs'][si],cp[0],gray)
            if geo is None or geo['residual']>.3:valid=False;break
            rows.append({'head_id':hid,'head':h,'staff_index':si,'staff':str(sis.index(si)+1),'value':vv,'geometry':geo,'actual_pitch':['CDEFGAB'[geo['index']%7],geo['index']//7]})
        if not valid or len(rows)!=len(nn):continue
        lookup={r['head_id']:r for r in rows};owners={};used=set()
        for i,n in nn:
            if i not in assigned:continue
            a=assigned[i];hid=a['head_id']
            if hid not in lookup or hid in used or lookup[hid]['staff']!=mapping[i]['staff']:valid=False;break
            r=lookup[hid]
            if r['geometry']['index']!=mapping[i]['octave']*7+'CDEFGAB'.index(mapping[i]['step']):valid=False;break
            owners[i]=hid;used.add(hid)
        if not valid:continue
        options={i:[hid for hid,r in lookup.items()if hid not in used and r['staff']==mapping[i]['staff']and abs(r['head']['center'][0]-n['token']['image_coordinates'][0])<=2*unit]for i,n in nn if i not in owners and n['token'].get('image_coordinates')}
        if len(options)+len(owners)!=len(nn):continue
        recovered=unique_matching(options)
        if recovered is None:continue
        owners.update(recovered)
        if set(owners.values())!=set(lookup):continue
        for i,n in nn:
            r=lookup[owners[i]];c=mapping[i];r.update(baseline_ordinal=i,ordinal=by_node[id(c['node'])],token_index=n['token']['token_index'],source_note={k:c[k]for k in IDENTITY},source_type=c['node'].findtext('type'),source_dots=len(c['node'].findall('dot')),recovered_previously_unowned=i in recovered)
        actual_rests=read_actual_rests(gray,seg,sis,[lb,rb],unit,[{**r,'physical_staff':seg['staffs'][r['staff_index']]}for r in rows])
        if actual_rests['uncertain']:review.append({'measure':mi,'reason':'actual_rest_dot_unresolved','details':actual_rests['uncertain']});continue
        if not current_rests[mi]and not actual_rests['rows']:continue
        rest_binding=bind_rests(original_rests[mi],tagged_rests[mi],current_rests[mi],actual_rests['rows'],tt,unit)
        if rest_binding is None:review.append({'measure':mi,'reason':'current_or_source_rest_identity_not_unique'});continue
        times=[v for v in stats['time_changes']if v['measure_index']<=mi and str(v['beats']).isdigit()and str(v['beat_type']).isdigit()]
        if not times:continue
        length=F(int(times[-1]['beats'])*4,int(times[-1]['beat_type']));partitions=enumerate_partitions(rows,rest_binding['source_rests'],str(length),unit)
        if len(partitions)!=1:continue
        partition=partitions[0];streams=partition['streams'];rr=[r for s in streams for r in s if not r.get('rest')];sr=[r for s in streams for r in s if r.get('rest')];proofs=[];hooks=[]
        fast=[r for r in streams[0]if not r.get('rest')];pp,covered=coupled_rails(gray,[r for r in fast if not r['value'].get('flag')],unit);covered.update(r['ordinal']for r in fast if r['value'].get('flag',{}).get('accepted'))
        if covered!={r['ordinal']for r in fast}:continue
        proofs.extend(pp)
        # All beamed slow roles must have actual continuous rails; mixed
        # values additionally require a physically connected secondary hook.
        for stream in streams[1:]:
            beamed=[r for r in stream if not r.get('rest')and r['value']['beam_level']>0];covered=set()
            for a,b in zip(beamed,beamed[1:]):
                va,vb=a['value'],b['value'];sa,sb=va['stem'],vb['stem']
                if va['up']!=vb['up']:continue
                line=physical_line((gray<130).astype('uint8')*255,[sa['x'],sa['free_y'],sb['x'],sb['free_y']],unit)
                if line is None:continue
                beam={**line,'attacks':[{'stem_x':r['value']['stem']['x'],'heads':[{'head_id':r['head_id'],'head_center':r['head']['center'],'stem_x':r['value']['stem']['x'],'stem_direction':r['value']['stem']['direction']}]}for r in [a,b]]};stack=trace_rails(gray,beam,unit)
                if stack is None or stack['count']!=min(va['beam_level'],vb['beam_level']):continue
                if va['beam_level']!=vb['beam_level']:
                    if sorted([va['beam_level'],vb['beam_level']])!=[1,2]:continue
                    high,low=(a,b)if va['beam_level']==2 else(b,a);hh=hook(gray,high,low,stack['actual_rails'][0],unit)
                    if hh is None:continue
                    hooks.append({'ordinal':high['ordinal'],'proof':hh})
                proofs.append({'ordinals':[a['ordinal'],b['ordinal']],'actual_rail':line,'stack':stack});covered|={a['ordinal'],b['ordinal']}
            if covered!={r['ordinal']for r in beamed}:valid=False;break
        if not valid:continue
        source_keys=[]
        for si in sis:
            if si not in key_cache:
                contexts=context['by_staff'].get(si,[]);staff_left=min(point['source_lines'][0][0]for point in seg['staffs'][si]['points']);headers=[r for r in contexts if r['accepted']and r['source_x']<staff_left+6*unit];header=headers[0]if len(headers)==1 else None;key_cache[si]=None if header is None else header_key(gray,seg['staffs'][si],header,seg['heads'],unit)
            kk=key_cache[si]
            if kk is None:valid=False;break
            key_values=[int(k.findtext('fifths'))for oldm in current_root.findall('part/measure')[:mi]for k in oldm.findall('attributes/key')if k.get('number',str(sis.index(si)+1))==str(sis.index(si)+1)and k.findtext('fifths')is not None]
            if not key_values or key_values[-1]!=kk['fifths']:valid=False;break
            source_keys.append(kk)
        if not valid:continue
        isolated=source_signs(gray,[{'measure':mi,'heads':[{'head_id':r['head_id'],'center':r['head']['center'],'staff':r['staff']}for r in rr]}],unit,{r['head_id']:lb['x']+.15*unit for r in rr});absence_cache={};pitch_changes=[]
        if any(g.get('cancellation_prefix_glyphs')for g in isolated.values()):continue
        for r in rr:r['explicit_source_accidental']=isolated.get(r['head_id'])
        groups=collections.defaultdict(list)
        for r in rr:
            step,octave=r['actual_pitch'];r['new_pitch']=[step,r['source_note']['alter'],octave];groups[(r['staff'],step,octave)].append(r)
        for(staff,step,octave),group in groups.items():
            key=source_keys[int(staff)-1]['fifths'];state=key_alter(step,key);ordered=sorted(group,key=lambda r:r['x'])
            for j,r in enumerate(ordered):
                old=r['source_note'];glyph=isolated.get(r['head_id'])
                if glyph is not None:state=glyph['alter']
                changed_geometry=(step,octave)!=(old['step'],old['octave'])
                if not changed_geometry and old['alter']==state and glyph is None:continue
                history=[];proven_state=key_alter(step,key)
                for q in ordered[:j+1]:
                    node=current[q['ordinal']]['node']
                    if node.find('tie')is not None or node.find('notations/tied')is not None:valid=False;break
                    sign=isolated.get(q['head_id'])
                    if sign is not None:proven_state=sign['alter'];history.append({'head_id':q['head_id'],'sign':sign})
                    else:
                        if q['head_id']not in absence_cache:absence_cache[q['head_id']]=exclude_sign(gray,q['head'],seg['staffs'][q['staff_index']],unit,lb['x'])
                        absent=absence_cache[q['head_id']]
                        if absent is None or not absent['accepted']:valid=False;break
                        history.append({'head_id':q['head_id'],'excluded_all_supported_source_signs':absent})
                if not valid:break
                assert proven_state==state
                r['new_pitch']=[step,proven_state,octave];r['pitch_proof']={'physical_key':source_keys[int(staff)-1],'same_staff_octave_carry_history':history,'ties_not_reinterpreted':True,'geometry':r['geometry']}
            if not valid:break
        if not valid:continue
        pitch_changes=[r['ordinal']for r in rr if r['new_pitch']!=[r['source_note'][k]for k in ['step','alter','octave']]]
        omitted=rest_binding['unmatched_model_rests'];proved_notes=[{**r,'physical_staff':seg['staffs'][r['staff_index']]}for r in rr]
        for omitted_rest in omitted:
            si=sis[int(omitted_rest['source_model_rest']['staff'])-1];negative=prove_rest_absence(gray,omitted_rest['point'],seg['staffs'][si],unit,proved_notes,proofs,isolated,lb['x'],rb['x'])
            if negative is None or not negative['accepted']:valid=False;review.append({'measure':mi,'reason':'unmatched_rest_source_absence_unproved','token':omitted_rest['token_index'],'evidence':negative});break
            omitted_rest['source_absence']=negative
        if not valid:continue
        ce=[]
        for event in current_clefs[(1,mi)]:
            if F(event['onset'])==0:continue
            staff=event['staff'];si=sis[int(staff)-1];options=[p for p in context['by_staff'].get(si,[])if p['accepted']and lb['x']<p['source_x']<rb['x']and(p['sign'],p['line'],p['octave_change'])==tuple(event['clef'])]
            if len(options)!=1:valid=False;break
            cp=options[0];after=[r for r in rr+sr if r['staff']==staff and r['x']>cp['box'][0]+cp['box'][2]+.2*unit]
            if not after:valid=False;break
            first=min(after,key=lambda r:r['x']);clefs=[c for c in cm.findall('attributes/clef')if c.get('number','1')==staff and(c.findtext('sign'),int(c.findtext('line')),int(c.findtext('clef-octave-change','0')))==tuple(event['clef'])]
            if len(clefs)!=1:valid=False;break
            attr=ET.Element('attributes');attr.append(copy.deepcopy(clefs[0]));ce.append({'onset':first['onset'],'xml':ET.tostring(attr,encoding='unicode'),'proof':cp})
        if not valid:continue
        fields_changed=[r['ordinal']for r in rr if(r['onset'],r['duration'],r['value']['type'],r['value']['dots'])!=(r['source_note']['onset'],r['source_note']['duration'],r['source_type'],r['source_dots'])]
        rest_fields=['staff','onset','duration','type','dots'];old_rest_counter=collections.Counter(tuple(r[k]for k in rest_fields)for r in current_rests[mi]);new_rest_counter=collections.Counter(tuple(r[k]for k in rest_fields)for r in sr);rest_changed=old_rest_counter!=new_rest_counter
        if not fields_changed and not pitch_changes and not rest_changed:continue
        proposals.append({'measure':mi,'source_rows':rr,'source_rails':proofs,'source_hooks':hooks,'source_clef_events':ce,'source_bar_length':str(length),'source_barlines':[lb,rb],'independent_columns':partition['independent_columns'],'fast_directions':partition['fast_directions'],'source_keys':source_keys,'recovered_existing_ordinals':sorted(recovered),'source_to_existing_ownership':owners,'changed_clock_or_value_ordinals':fields_changed,'changed_pitch_ordinals':pitch_changes,'source_rests':sr,'omitted_model_rests':omitted,'added_source_rest_ids':[r['source_rest_id']for r in sr if r['current_rest_index']is None],'rest_fields_changed':rest_changed,'reference_used':False})
    return {'proposals':proposals,'review':review,'primary':str(primary),'candidate':str(candidate),'candidate_sha256':sha(candidate),'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in [image,primary,tokens]],'source_clef_context':context,'reference_used':False,'no_pitched_notes_added_or_deleted':True}
