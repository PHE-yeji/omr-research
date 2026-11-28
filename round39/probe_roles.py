import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from source_shared_clock import physical_roles
from source_backbone_values import stem
from source_flag_anchored import read as anchored
OUT=ROOT/'round39';run=ROOT/'round38/entrypoint-final'
gray=cv2.imread(str(run/'baseline/page-01/source.png'),0)
seg=json.loads((run/'page-01/augmented-segmentation.json').read_text());u=json.loads((run/'page-01/beam-graph.json').read_text())['unit']
old=json.loads((ROOT/'round36/unrepaired-source-inventory.json').read_text());rows=[]
for r in old:
    if r['label']!=13 or r['head_assignment']is None:continue
    a=r['head_assignment'];h=a['head'];staff=seg['staffs'][a['staff_index']]
    roles=physical_roles(gray,h,staff,u)
    rows.append({'ordinal':r['ordinal'],'head_id':a['head_id'],'staff_index':a['staff_index'],'roles':roles,'stems':[s for up in [True,False] if(s:=stem(gray,h,u,up))is not None]})
    print(json.dumps({'ordinal':r['ordinal'],'head':a['head_id'],'stems':[s['direction']for s in rows[-1]['stems']],'roles':[(v['type'],v['dots'],v['up'],bool(v.get('flag')))for v in roles]}),flush=True)
(OUT/'roles.json').write_text(json.dumps(rows,indent=2))
cv2.imwrite(str(OUT/'source13-full.png'),gray[2240:2790,365:1100])
