"""Persist source-only revised physical identities without altering any score."""
import json,sys,cv2,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round51'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_adjacent_whole import read as adjacent
from source_ledger_head_shapes import read as shapes
from source_backbone_values import stem
from source_alternating_clock import source_dots
load=lambda p:json.loads(Path(p).read_text());source=load(ROOT/'round50/measure2-inventory.json');g=cv2.imread(source['source'],0);seg=load(source['segmentation']);u=source['unit'];rows=[];consumed=set()
for r in source['physical_head_inventory']:
    paired=adjacent(g,r['head'],u)
    if paired is None:continue
    for b in paired['bodies']:rows.append({'source_original_head_id':r['head_id'],'kind':b['kind'],'head':b['head'],'proof':paired,'actual_stems':b['actual_stems'],'written_duration':'4'if b['kind']=='whole'else'1','correct_model_ownership_not_claimed':True})
    for q in source['physical_head_inventory']:
        if any(np.hypot(*(np.array(q['head']['center'])-b['center']))<.4*u for b in paired['bodies']):consumed.add(q['head_id'])
    consumed.add(r['head_id'])
for r in source['physical_head_inventory']:
    if r['head_id']in consumed:continue
    ss=shapes(g,r['head'],seg['staffs'][r['staff_index']],u);good=[s for s in ss if s['accepted']]
    rows.append({'source_original_head_id':r['head_id'],'head':r['head'],'kind':good[0]['kind']if len(good)==1 else None,'shape_proofs':ss,'source_pitch':r['source_pitch'],'actual_stems':[s for up in[True,False]if(s:=stem(g,r['head'],u,up))is not None],'dot_candidates':source_dots(g,r['head'],u),'decoder_note_correspondence':r['owners'],'no_schedule_inferred_from_reference':True})
result={'source':source['source'],'physical_barlines':source['barlines'],'staff_indices':source['staff_indices'],'source_physical_heads':rows,'heads':len(rows),'replaced_wide_blob_and_duplicates':sorted(consumed),'reference_used':False,'candidate_not_modified':True,'full_schedule_and_expression_ownership_not_certified':True};(ROOT/'round51/source-only-inventory.json').write_text(json.dumps(result,indent=2));print(json.dumps({'physical_heads':len(rows),'kinds':[(r['source_original_head_id'],r['kind'])for r in rows],'score_not_modified':True}))
