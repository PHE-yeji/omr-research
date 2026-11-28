"""Rebind complete physical chord clocks after a proven wide-body split.

Exact source pitches/values own existing notes first. One remaining source role
may own one remaining prediction only after a complete bijection, independent
four/five-line context, source key/sign evidence and complete per-staff clocks.
No expected score, bar, pitch list or target note count is used.
"""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_chord_inventory import read as inventory
from source_chord_partition import partition
from score_mapping import align
from source_temporal_notes import read as temporal
from source_meter_numeric_words import detect as meters
from source_legacy_header_key import read as header_key
from source_legacy_glyph_ownership import read as signs
from source_sign_exclusion import read as exclude_sign
from source_actual_rests import events as rest_events,bind as bind_rests
from source_clock import replay
from source_counterstem_clock import unique_matching
from normalize_musicxml import key_alter
from tuplet_digits import detect as digits
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']

def numeric_groups(g,rows,rails,u):
    groups=[];remaining={i for b in rails for i in b['ordinals']}
    while remaining:
        component={min(remaining)}
        while True:
            expanded=component|{i for b in rails if component&set(b['ordinals'])for i in b['ordinals']}
            if expanded==component:break
            component=expanded
        remaining-=component;members=sorted([rows[i]for i in component],key=lambda r:r['x']);proofs=[b for b in rails if set(b['ordinals'])<=component]
        directions={r['value']['stem']['direction']for r in members}
        if len(directions)!=1:raise ValueError('source_beam_direction_not_unique')
        beam={**proofs[0]['actual_rail'],'id':len(groups),'x_start':members[0]['value']['stem']['x'],'x_end':members[-1]['value']['stem']['x'],'attack_count':len(members),'attacks':[{'stem_x':r['value']['stem']['x'],'head_ids':[r['id']],'heads':[{'stem_direction':r['value']['stem']['direction'],'head_id':r['id']}]}for r in members]}
        groups.append({'ordinals':sorted(component),'source_rail_group':beam,'digit_candidates':digits(g,{'unit':u,'beams':[beam]})})
    return groups
def bind_current(base,current):
    output={};groups=collections.defaultdict(list);now=collections.defaultdict(list)
    for i,n in enumerate(base):groups[(n['measure'],n['staff'],n['voice'])].append((i,n))
    for i,n in enumerate(current):now[(n['measure'],n['staff'],n['voice'])].append((i,n))
    signature=lambda n:(n['step'],n['alter'],n['octave'],n['grace'],n['node'].findtext('type'),len(n['node'].findall('dot')))
    if set(groups)!=set(now):return None
    for key,rr in groups.items():
        cc=now[key]
        if len(rr)!=len(cc)or[signature(n)for i,n in rr]!=[signature(n)for i,n in cc]:return None
        for(i,n),(j,m)in zip(rr,cc):output[i]=j
    return output
def plan(image,primary,tokens,seg,u,candidate):
    image,primary,tokens,candidate=map(Path,[image,primary,tokens,candidate]);g=cv2.imread(str(image),0);root=ET.parse(primary).getroot();current_root=ET.parse(candidate).getroot();tt=json.loads(tokens.read_text());base,reject=align(root,tt)
    if reject:return {'proposals':[],'review':[{'reason':'generator_identity_not_exact'}],'reference_used':False}
    try:current=temporal(current_root)
    except ValueError as e:
        if str(e)!='Conflicting simultaneous physical clef events':raise
        return {'proposals':[],'review':[{'reason':'contradictory_timed_clef_context'}],'reference_used':False}
    if len(root.findall('part'))!=1 or len(root.findall('part/measure'))!=len(current_root.findall('part/measure'))or len(base)!=len(current):return {'proposals':[],'review':[{'reason':'part_measure_or_pitched_inventory_changed'}],'reference_used':False}
    binding=bind_current(base,current)
    if binding is None:return {'proposals':[],'review':[{'reason':'current_source_voice_order_identity_not_unique'}],'reference_used':False}
    data=inventory(g,seg,tt,u);meter=meters(g,seg);oldrest=rest_events(root);taggedrest=rest_events(replay(tt,[]));currentrest=rest_events(current_root);proposals=[];review=[]
    for c in data['candidates']:
        if c['issues']:review.append({'source_barlines':[b['x']for b in c['barlines']],'reason':'incomplete_physical_inventory','details':c['issues']});continue
        rows=copy.deepcopy(c['rows']);lookup={r['id']:r for r in rows};lb,rb=c['barlines'];sis=c['staff_indices'];model=[]
        try:groups=numeric_groups(g,rows,c['source_rails'],u)
        except ValueError as e:review.append({'source_barlines':[lb['x'],rb['x']],'reason':str(e)});continue
        if any(d['classification']['accepted']for group in groups for d in group['digit_candidates']):review.append({'source_barlines':[lb['x'],rb['x']],'reason':'actual_printed_numeric_tuplet_candidate_requires_separate_proof','groups':groups});continue
        for i,n in enumerate(base):
            point=n['token'].get('image_coordinates')
            if point is None:continue
            x,y=point
            if not lb['x']<x<rb['x']:continue
            same_staff=[j for j in range(len(seg['staffs']))if j%2==int(n['staff'])-1];near=min(same_staff,key=lambda si:abs(np.mean([p[1]for p in seg['staffs'][si]['points'][0]['source_lines']])-y))
            if near in sis:model.append((i,n))
        measures={n['measure']for i,n in model}
        if len(measures)!=1:continue
        mi=next(iter(measures));whole=[(i,n)for i,n in enumerate(base)if n['measure']==mi]
        if {i for i,n in model}!={i for i,n in whole}or len(model)!=len(rows)or any(n['grace']for i,n in model):continue
        if any(q.find('time-modification')is not None for q in current_root.findall('part/measure')[mi-1].findall('note')):continue
        actual_meters=[];lengths=[]
        for si in sis:
            mm=[m for m in meter['accepted']if m['staff_index']==si and m['x']<rb['x']]
            if len(mm)!=1:break
            actual_meters.append(mm[0]);lengths.append(F(mm[0]['numerator']*4,mm[0]['denominator']))
        if len(lengths)!=2 or len(set(lengths))!=1:continue
        times=[t for m in current_root.findall('part/measure')[:mi]for t in m.findall('attributes/time')]
        if not times or times[-1].find('senza-misura')is not None or not times[-1].findtext('beats','').isdigit()or F(int(times[-1].findtext('beats'))*4,int(times[-1].findtext('beat-type')))!=lengths[0]:continue
        length=lengths[0];parts={s:partition([a for a in c['attacks']if a['staff']==s],length,u)for s in['1','2']}
        if any(len(p)!=1 for p in parts.values()):continue
        streams=[{'staff':s,'attacks':stream}for s,p in parts.items()for stream in p[0]];allattacks=[a for s in streams for a in s['attacks']]
        if any(abs(a['column_x']-b['column_x'])<.65*u and a['onset']!=b['onset']for a in allattacks for b in allattacks):continue
        # Source keys on both staves must independently agree with current XML.
        keys=[];valid=True
        for si in sis:
            contexts=data['clef_context']['by_staff'].get(si,[]);left=min(p['source_lines'][0][0]for p in seg['staffs'][si]['points']);headers=[p for p in contexts if p['accepted']and p['source_x']<left+6*u]
            kk=header_key(g,seg['staffs'][si],headers[0],seg['heads'],u)if len(headers)==1 else None;values=[int(k.findtext('fifths'))for m in current_root.findall('part/measure')[:mi]for k in m.findall('attributes/key')if k.get('number',str(sis.index(si)+1))==str(sis.index(si)+1)]
            if kk is None or not values or values[-1]!=kk['fifths']:valid=False;break
            keys.append(kk)
        if not valid:continue
        # Strong source value/pitch identity pins each correct prediction. The
        # remaining complete inventory is not filled using melody similarity.
        candidates={}
        for i,n in model:
            point=n['token']['image_coordinates'];candidates[i]=[r['id']for r in rows if r['staff']==n['staff']and(r['step'],r['octave'])==(n['step'],n['octave'])and(r['value']['type'],r['value']['dots'])==(n['node'].findtext('type'),len(n['node'].findall('dot')))and abs(r['x']-point[0])<2*u]
        active={i:ids for i,ids in candidates.items()if ids};pinned=unique_matching(active)
        if pinned is None:continue
        remaining_model=[i for i,n in model if i not in pinned];remaining_source=[r['id']for r in rows if r['id']not in pinned.values()]
        if len(remaining_model)>1 or len(remaining_model)!=len(remaining_source):continue
        if remaining_model:
            i=remaining_model[0];r=lookup[remaining_source[0]];n=base[i]
            if n['staff']!=r['staff']or n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None:continue
            pinned[i]=r['id']
        if len(pinned)!=len(rows)or len(set(pinned.values()))!=len(rows):continue
        explicit=signs(g,[{'measure':mi,'heads':[{'head_id':j,'center':r['head']['center'],'staff':r['staff']}for j,r in enumerate(rows)]}],u,{j:lb['x']+.15*u for j,r in enumerate(rows)})
        if any(s.get('cancellation_prefix_glyphs')for s in explicit.values()):continue
        for i,hid in pinned.items():
            r=lookup[hid];n=current[binding[i]];r.update(ordinal=binding[i],baseline_ordinal=i,token=base[i]['token'],source_note={k:n[k]for k in FIELDS},new_pitch=[r['step'],n['alter'],r['octave']],old_type=n['node'].findtext('type'),old_dots=len(n['node'].findall('dot')),binding_basis='complete_unique_residual'if i in remaining_model else'exact_pitch_written_value_and_attention_x')
            if(r['step'],r['octave'])!=(n['step'],n['octave']):
                key=keys[int(r['staff'])-1];same=[q for q in rows if q['staff']==r['staff']and q['step']==r['step']and q['octave']==r['octave']and q['x']<r['x']-.3*u]
                if same:valid=False;break
                j=rows.index(r);sign=explicit.get(j)
                if sign is not None:alter=sign['alter'];proof={'explicit_source_sign':sign,'source_key':key}
                else:
                    absent=exclude_sign(g,r['head'],seg['staffs'][r['staff_index']],u,lb['x'])
                    if absent is None or not absent['accepted']:valid=False;break
                    alter=key_alter(r['step'],key['fifths']);proof={'all_supported_source_signs_excluded':absent,'source_key':key,'no_prior_same_staff_octave_source_attack':True}
                r['new_pitch']=[r['step'],alter,r['octave']];r['pitch_proof']=proof
        if not valid:continue
        source_rests=[a['proof']for a in c['attacks']if a['rest']];restbinding=bind_rests(oldrest[mi],taggedrest[mi],currentrest[mi],source_rests,tt,u)
        if restbinding is None or restbinding['unmatched_model_rests']or any(r['current_rest_index']is None for r in restbinding['source_rests']):continue
        byrest={tuple(r['proof']['box']):r for r in restbinding['source_rests']};usedvoices=set()
        # Keep an existing voice number when strongly bound physical members
        # select it uniquely; never import reference voice labels.
        for stream in streams:
            votes=collections.Counter(current[lookup[h]['ordinal']]['voice']for a in stream['attacks']for h in a['heads']);choices=[v for v,count in votes.items()if count==max(votes.values(),default=0)and v not in usedvoices]
            if len(choices)!=1:valid=False;break
            stream['voice']=choices[0];usedvoices.add(choices[0])
            for a in stream['attacks']:
                a['voice']=stream['voice']
                for hid in a['heads']:lookup[hid].update(onset=a['onset'],voice=stream['voice'],attack_id=a['id'])
                if a['rest']:a['binding']=byrest[tuple(a['proof']['proof']['box'])]
        if not valid:continue
        proposals.append({'measure':mi,'unit':u,'source_rows':rows,'source_streams':streams,'source_keys':keys,'source_meters':actual_meters,'bar_length':str(length),'source_barlines':c['barlines'],'source_rails':c['source_rails'],'source_full_beam_groups':groups,'source_body_pairs':c['paired_body_proofs'],'existing_source_bijection':pinned,'residual_binding_model_ordinals':remaining_model,'existing_model_note_count_retained':True,'all_physical_heads_and_stem_chords_complete':True,'reference_used':False})
    return {'proposals':proposals,'review':review,'candidate':str(candidate),'candidate_sha256':sha(candidate),'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in[image,primary,tokens]],'reference_used':False}
