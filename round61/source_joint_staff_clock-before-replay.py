"""Source-complete joint event clocks and independently proved grace anchors."""
import collections,copy,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_complete_role_inventory import read as inventory
from source_staff_grid_prefix import extend
from source_joint_clock_projection import derive,choose_voices
from source_ordinary_staff_clock import complete_vertical_inventory,FIELDS
from source_consensus_ruler_pitch import read as ruler_pitch
from source_small_clef_context import at
from source_stem_chord_clock import numeric_groups
from source_structural_beam_numerals import read as exclude_digits,actual_signs
from source_actual_rests import events as rest_events
from source_document_ties import sha
from score_mapping import align
from source_temporal_notes import read

def grace_anchor(gr,rows,u):
    x,y=gr['head']['center'];direction=gr['source_grace_proof']['source_flag']['proof']['source_stem']['direction'];staff=gr['source_note']['staff']
    pitch=[gr['source_note'][k]for k in ['step','alter','octave']]
    anchors=[r for r in rows if r['staff']==staff and .6*u<r['x']-x<3*u and r['new_pitch']==pitch and r['value']['stem']is not None and r['value']['stem']['direction']==direction]
    if len(anchors)!=1:return None
    a=anchors[0]
    return dict(anchor_id=a['id'],anchor_ordinal=a['ordinal'],staff=a['staff'],voice=a['voice'],onset=a['onset'],stem=direction)

def plan(image,primary,tokens,segmentation,beam_graph,candidate):
    from source_small_clef_context import templates as clefs
    from source_consensus_preserved_grace import templates as graces
    from source_component_flags import glyphs as flags
    from source_fast_flags import glyphs as oldflags
    clefs.cache_clear();graces.cache_clear();flags.cache_clear();oldflags.cache_clear()
    try:return _plan(image,primary,tokens,segmentation,beam_graph,candidate)
    finally:clefs.cache_clear();graces.cache_clear();flags.cache_clear();oldflags.cache_clear()

def _plan(image,primary,tokens,segmentation,beam_graph,candidate):
    inputs={k:Path(v).resolve()for k,v in dict(image=image,primary=primary,tokens=tokens,segmentation=segmentation,beam_graph=beam_graph).items()};candidate=Path(candidate).resolve();proposals=[];review=[]
    result=lambda:{'proposals':proposals,'review':review,'inference_inputs':{k:str(v)for k,v in inputs.items()},'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in inputs.values()],'candidate':str(candidate),'candidate_sha256':sha(candidate),'reference_used':False}
    g=cv2.imread(str(inputs['image']),0);seg,prefix=extend(g,json.loads(inputs['segmentation'].read_text()));u=json.loads(inputs['beam_graph'].read_text())['unit'];tt=json.loads(inputs['tokens'].read_text());base,reject=align(ET.parse(inputs['primary']).getroot(),tt);root=ET.parse(candidate).getroot()
    if reject or len(root.findall('part'))!=1:return result()
    try:now=read(root)
    except ValueError:return result()
    search=[n['token'].get('image_coordinates')for n in base if n['grace']]
    if not search:return result()
    source=inventory(g,seg,tt,u,search);rests=rest_events(root)
    for c in source['candidates']:
        if c['issues']or not c.get('source_reduced_graces')or any(r.get('two_actual_stem_roles')for r in c['rows']):continue
        lb,rb=c['barlines'];sis=c['staff_indices'];models=[]
        for i,n in enumerate(base):
            point=n['token'].get('image_coordinates')
            if point is None or not lb['x']<point[0]<rb['x']:continue
            eligible=[j for j in range(len(seg['staffs']))if j%2==int(n['staff'])-1];nearest=min(eligible,key=lambda j:abs(np.mean([p[1]for p in seg['staffs'][j]['points'][0]['source_lines']])-point[1]))
            if nearest in sis:models.append(n)
        mm={n['measure']for n in models}
        if len(mm)!=1:continue
        mi=next(iter(mm));current=[(i,n)for i,n in enumerate(now)if n['measure']==mi];rows=copy.deepcopy(c['rows']);lookup={r['id']:r for r in rows};valid=True
        regular=[(i,n)for i,n in current if not n['grace']]
        signature=lambda r:(r['staff'],r['step'],r['octave'],r['value']['type'],r['value']['dots'])
        bysource=collections.defaultdict(list);bycurrent=collections.defaultdict(list)
        for r in rows:bysource[signature(r)].append(r)
        for i,n in regular:bycurrent[n['staff'],n['step'],n['octave'],n['node'].findtext('type'),len(n['node'].findall('dot'))].append((i,n))
        if set(bysource)!=set(bycurrent):continue
        for key,rr in bysource.items():
            nn=bycurrent[key]
            if len(rr)!=len(nn)or len(rr)>1 and len({n['voice']for i,n in nn})!=1:valid=False;break
            rr.sort(key=lambda r:r['x']);nn.sort(key=lambda q:q[0])
            for r,(i,n)in zip(rr,nn):
                if n['chord']or n['node'].find('time-modification')is not None:valid=False;break
                r.update(ordinal=i,source_note={k:n[k]for k in FIELDS},new_pitch=[n['step'],n['alter'],n['octave']])
        if not valid:continue
        grace_rows=[]
        for i,n in current:
            if not n['grace']:continue
            candidates=[]
            for gr in c['source_reduced_graces']:
                staff=str(sis.index(gr['staff_index'])+1)
                if staff!=n['staff']:continue
                cp=at(source['clef_context'],gr['staff_index'],gr['head']['center'][0]);geo=None if cp is None else ruler_pitch(g,gr['head'],seg['staffs'][gr['staff_index']],cp[0],u)
                if geo is None or geo['index']!=n['octave']*7+'CDEFGAB'.index(n['step'])or gr['source_grace_proof']['written_type']!=n['node'].findtext('type'):continue
                candidates.append((gr,geo))
            if len(candidates)!=1 or n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None:valid=False;break
            gr,geo=candidates[0];grace_rows.append({'ordinal':i,'source_note':{k:n[k]for k in FIELDS},'head':gr['head'],'source_head_id':gr['id'],'staff_index':gr['staff_index'],'geometry':geo,'source_grace_proof':gr['source_grace_proof']})
        if not valid or len(grace_rows)!=len(c['source_reduced_graces'])or len({r['source_head_id']for r in grace_rows})!=len(grace_rows):continue
        vertical=[]
        for si in sis:
            rr=[r for r in rows if r['staff_index']==si]
            vv=complete_vertical_inventory(g,seg['staffs'][si],c['barlines'],rr,u)
            # Reduced grace stem must be independently owned too if it reaches
            # the ordinary-stem scanner; complete original grace proof pins it.
            if not vv['accepted']:
                for obj in vv['objects']:
                    if obj['source_roles']:continue
                    x,y,w,h=obj['box'];possible=[]
                    for gr in grace_rows:
                        if gr['staff_index']!=si:continue
                        s=gr['source_grace_proof']['source_flag']['proof']['source_stem'];lo,hi=sorted([s['head_y'],s['free_y']]);overlap=max(0,min(y+h,hi)-max(y,lo))
                        if abs(x+(w-1)/2-s['x'])<.25*u and overlap>.8*(hi-lo)and overlap>.75*h:possible.append(gr['source_head_id'])
                    if len(possible)==1:obj['source_roles']=possible;obj['positive_reduced_grace_stem']=True
                if all(len(o['source_roles'])==1 and not o['touches_boundary']and o['box'][2]<=.45*u for o in vv['objects']):vv['accepted']=True
            vertical.append(vv)
        if any(not v['accepted']for v in vertical):review.append({'measure':mi,'reason':'independent_vertical_inventory_unproved','proof':vertical});continue
        clock=derive(c,u)
        if not clock['accepted']:review.append({'measure':mi,'reason':'joint_source_event_clock_not_unique','proof':clock});continue
        times=[t for m in root.findall('part/measure')[:mi]for t in m.findall('attributes/time')];length=F(clock['solutions'][0]['length'])
        if not times or times[-1].find('senza-misura')is not None or not times[-1].findtext('beats','').isdigit()or F(int(times[-1].findtext('beats'))*4,int(times[-1].findtext('beat-type')))!=length:continue
        source_rests=[a for a in c['attacks']if a['rest']];restbindings={};unclaimed=set(range(len(rests[mi])))
        for a in source_rests:
            rr=[r for r in rests[mi]if r['index']in unclaimed and(r['staff'],r['type'],r['dots'],r['duration'])==(a['staff'],a['type'],a['dots'],a['duration'])]
            if len(rr)!=1:valid=False;break
            r=rr[0];unclaimed.remove(r['index']);restbindings[tuple(a['proof']['proof']['box'])]={'current_rest_index':r['index'],'source_model_rest':{k:r[k]for k in['staff','voice','onset','duration','type','dots','grace']},'proof':a['proof']['proof']}
        if not valid or unclaimed:continue
        chosen=choose_voices(clock['solutions'],rows,restbindings)
        if chosen is None:review.append({'measure':mi,'reason':'voice_label_assignment_not_unique'});continue
        minimum=chosen['label_transfer_count'];streams=chosen['streams'];rest_targets=[]
        for stream in streams:
            for a in stream['attacks']:
                for h in a['heads']:lookup[h].update(onset=a['onset'],voice=stream['voice'])
                if a['rest']:rest_targets.append({'index':a['binding']['current_rest_index'],'staff':a['staff'],'voice':stream['voice'],'onset':a['onset'],'duration':a['duration'],'source_proof':a['binding']['proof']})
        for gr in grace_rows:
            anchor=grace_anchor(gr,rows,u)
            if anchor is None:valid=False;break
            gr.update(anchor)
        if not valid:continue
        for r in rows:
            old=r['source_note'];n=now[r['ordinal']]['node']
            if any(r[k]!=old[k]for k in['onset','voice'])and(n.find('tie')is not None or n.find('notations/tied')is not None):valid=False;break
        if not valid:continue
        groups=numeric_groups(g,rows,c['source_rails'],u);signs=actual_signs(g,rows,u)
        for group in groups:group['supported_digit_exclusion']=exclude_digits(g,group['source_rail_group'],u,rows,signs,c['barlines'])
        if any(not q['supported_digit_exclusion']['excluded']or any(d['classification']['accepted']for d in q['digit_candidates'])for q in groups):review.append({'measure':mi,'reason':'actual_beam_numeral_ambiguity'});continue
        if not any(r['onset']!=r['source_note']['onset']or r['voice']!=r['source_note']['voice']for r in rows)and not any(gr['onset']!=gr['source_note']['onset']or gr['voice']!=gr['source_note']['voice']for gr in grace_rows)and not any(t['onset']!=rests[mi][t['index']]['onset']or t['voice']!=rests[mi][t['index']]['voice']for t in rest_targets):continue
        proposals.append({'measure':mi,'unit':u,'staffs':['1','2'],'source_rows':rows,'source_streams':streams,'source_graces':grace_rows,'source_rest_targets':rest_targets,'source_rails':c['source_rails'],'source_full_beam_groups':groups,'joint_source_clock_proof':clock,'voice_labels_only_assignment_proof':{'minimum_transfer_count':minimum,'unique_minimum_assignment':True,'labels_not_used_for_clock_projection':True},'independent_vertical_inventory':vertical,'bar_length':str(length),'no_written_value_pitch_or_duration_change':True,'no_fixed_grace_duration_or_unprinted_ratio':True})
    return result()
