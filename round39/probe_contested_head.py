"""Diagnose ownership conflicts without deleting any model note."""
import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round39';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'rhythm')];from source_alternating_clock import value
data=json.loads((ROOT/'round36/unrepaired-source-inventory.json').read_text());notes=[r for r in data if r['label']==13];gray=cv2.imread(str(ROOT/'round36/entrypoint-final/baseline/page-01/source.png'),0);seg=json.loads((ROOT/'round36/entrypoint-final/page-01/augmented-segmentation.json').read_text());u=json.loads((ROOT/'round36/entrypoint-final/page-01/beam-graph.json').read_text())['unit'];target=next(r for r in notes if r['token']['token_index']==398);candidates=[]
for hid,h in enumerate(seg['heads']):
    x,y=h['center']
    if abs(x-target['token']['image_coordinates'][0])>2*u or not 2300<y<2500:continue
    owners=[{'ordinal':r['ordinal'],'token':r['token'],'model':r['model']}for r in notes if r['head_assignment']and r['head_assignment']['head_id']==hid];si=8;v=value(gray,h,seg['staffs'][si],u);candidates.append({'head_id':hid,'head':h,'current_source_value':v,'owners':owners})
result={'unassigned_model_note':target,'nearby_actual_heads':candidates,'candidate_not_modified':True,'unassigned_does_not_mean_false_note':True,'requires_complete_clock_and_source_role_inventory':True};(OUT/'contested-head-diagnosis.json').write_text(json.dumps(result,indent=2));print(json.dumps([{'head_id':r['head_id'],'center':r['head']['center'],'type':None if not r['current_source_value']else r['current_source_value']['type'],'owners':[o['token']['token_index']for o in r['owners']]}for r in candidates],indent=2))
