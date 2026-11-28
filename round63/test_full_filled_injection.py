import json,sys
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round63'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_hollow_cluster_recovery import read
from source_mixed_lobes import templates
O=R/'round63';m=json.loads((R/'round62/actual-complete-satie/manifest.json').read_text());row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];blob=next(q['head']for q in seg['mask_core_recovery']['removed_invalid_heads']if q['old_id']==192);g=cv2.imread(str(case/'source.png'),0);rr=[]
for t in templates(round(u,1)):
 if t['kind']!='filled':continue
 im=g.copy();a=t['ink'];h,w=a.shape;cx,cy=1511,662;region=im[cy-h//2:cy-h//2+h,cx-w//2:cx-w//2+w];region[a>0]=0;p=read(im,blob,seg['staffs'][1],u);rr.append({'font':t['font'],'accepted':p['accepted'],'reason':p.get('reason')});cv2.imwrite(str(O/f'full-filled-injection-{t["font"]}.png'),im)
(O/'full-filled-injection-diagnosis.json').write_text(json.dumps(rr,indent=2));print(rr)
