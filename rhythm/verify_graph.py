"""Source-backed checks for diagnostic head splitting and beam connectivity."""
import copy,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'rhythm'))
from split_touching_heads import augment
from beam_graph import detect
case=ROOT.parent/'reuse-validation/runs/liebestraum3-p02';folder=ROOT/'rhythm/controls';folder.mkdir(exist_ok=True)
seg=json.loads((case/'segmentation.json').read_text());mask_dir=ROOT/'rhythm/liszt-p2-masks'
aug=json.loads((ROOT/'rhythm/liszt-p2-augmented.json').read_text());graph=json.loads((ROOT/'rhythm/liszt-p2-augmented-beams.json').read_text())
gray=cv2.imread(str(case/'source.png'),0);unit=graph['unit']
reference={'basis':'Manual count of the actual cadenza source: upper first-system run has 28 stems each with two heads; last-system upper run has three 12-stem beams of double notes.',
           'first_system_upper_attacks':28,'first_system_upper_heads':56,
           'last_system_upper_attacks':36,'last_system_upper_heads':72,
           'visually_checked_split_old_head_ids':[198,197,189,188,175,107],
           'source_tuplet_ratio_established':False,'performance_duration_established':False}
(ROOT/'reference/rhythm-graph-manual.json').write_text(json.dumps(reference,indent=2))
top=[b for b in graph['beams'] if 2300<b['slope']*(b['x_start']+b['x_end'])/2+b['intercept']<2400 and b['attack_count']>=8]
last=[b for b in graph['beams'] if 2900<b['slope']*(b['x_start']+b['x_end'])/2+b['intercept']<3000 and b['attack_count']>=8]
assert len(top)==1 and top[0]['attack_count']==28 and top[0]['heads']==56
assert sum(b['attack_count'] for b in last)==36 and sum(b['heads'] for b in last)==72
assert sorted(p['old_head_id'] for p in aug['touching_head_splits'])==sorted(reference['visually_checked_split_old_head_ids'])
rows=[]
# Keep model mask unchanged: source-pixel evidence must still be essential.
edited=gray.copy()
for p in aug['touching_head_splits']:
    x,y=p['new_centers'][0]
    edited[round(y-.22*unit):round(y+.22*unit)+1,round(x-.35*unit):round(x+.35*unit)+1]=255
image=folder/'upper_lobes_removed.png';cv2.imwrite(str(image),edited)
removed=augment(image,seg,mask_dir)
original_ids=set(reference['visually_checked_split_old_head_ids'])
remaining_ids={p['old_head_id'] for p in removed['touching_head_splits']}
rows.append({'condition':'erase_one_actual_lobe_keep_model_mask','passed':not original_ids.intersection(remaining_ids),
             'original_proposals_remaining':sorted(original_ids.intersection(remaining_ids))})
# Remove actual beam pixels, leaving source heads and their mask intact.
edited=gray.copy();beam=top[0]
for x in range(beam['x_start']-round(.4*unit),beam['x_end']+round(.4*unit)):
    y=round(beam['slope']*x+beam['intercept'])
    edited[max(0,y-round(.5*unit)):y+round(.5*unit)+1,x]=255
image=folder/'upper_beam_removed.png';cv2.imwrite(str(image),edited)
removed_graph=detect(image,aug)
survivors=[b for b in removed_graph['beams'] if b['attack_count']>=20 and
           abs(b['slope']*1700+b['intercept']-(beam['slope']*1700+beam['intercept']))<unit]
rows.append({'condition':'erase_actual_beam_keep_heads','passed':not survivors,'surviving_long_target_beams':len(survivors)})
# Absolute source coordinates cannot be part of recognition rules.
dx,dy=37,23;shifted=cv2.copyMakeBorder(gray,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255)
translated=copy.deepcopy(aug)
for h in translated['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
for staff in translated['staffs']:
    for point in staff['points']:point['source_lines']=[[x+dx,y+dy] for x,y in point['source_lines']]
translated_graph=detect(shifted,translated)
signature=lambda a:sorted((b['attack_count'],b['heads']) for b in a['beams'] if b['attack_count']>=8)
rows.append({'condition':'translate_image_staffs_heads','passed':signature(graph)==signature(translated_graph),
             'original_signature':signature(graph),'translated_signature':signature(translated_graph)})
result={'diagnostic_only':True,'rhythm_corrected_in_musicxml':False,'expected_counts_used_in_inference':False,
        'actual_source_split_proposals_checked':6,'first_system_upper_attacks':28,'first_system_upper_heads':56,
        'last_system_upper_attacks':36,'last_system_upper_heads':72,'controls':rows,
        'controls_passed':sum(r['passed'] for r in rows),'controls_total':len(rows),
        'tuplet_ratio_or_performance_duration_inferred':False}
(ROOT/'rhythm/verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
