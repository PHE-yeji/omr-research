import json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round62'),str(R/'rhythm'),str(R/'scripts')]
from source_volta_continuation_shapes import read
O=R/'round62';m=json.loads((R/'round61/new-work-satie/first-inference/manifest.json').read_text());rows=[]
for p in m['pages']:
 c=Path(p['case']);g=cv2.imread(str(c/'source.png'),0);seg=json.loads((c/'segmentation.json').read_text())
 for si in range(0,len(seg['staffs'])-1,2):rows.append({'page':p['page'],'staff_index':si,'proof':read(g,seg['staffs'][si],seg['staffs'][si+1])})
(O/'shape-probe-v1.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'page':q['page'],'staff':q['staff_index'],'rows':[{k:v for k,v in r.items()if k not in ['source_bar_boundaries']}for r in q['proof']['rows']]}for q in rows],indent=2))
