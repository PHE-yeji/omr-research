"""Isolate two independently detected slash arms before re-reading a flag."""
import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round27'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_flag_values import read as flag
p=json.loads((ROOT/'round27/clock-v1/plan.json').read_text())['proposals'][0]['graces'][0];g=cv2.imread(str(ROOT/'round20/first-inference/baseline/page-04/source.png'),0);u=json.loads((ROOT/'round20/first-inference/page-04/beam-graph.json').read_text())['unit'];line=p['actual_slash']['slash'];ss=p['actual_stem'];im=g.copy()
for side in [-1,1]:
    x1=ss['x']+side*.13*u;x2=ss['x']+side*.9*u;y1=line['slope']*x1+line['intercept'];y2=line['slope']*x2+line['intercept'];cv2.line(im,(round(x1),round(y1)),(round(x2),round(y2)),255,4)
cv2.imwrite(str(ROOT/'round27/grace-without-slash-probe.png'),cv2.resize(im[480:560,405:462],None,fx=5,fy=5,interpolation=cv2.INTER_NEAREST));rows=[]
for scale in [.65,.675,.7,.75,.8,1]:
    proof=flag(im,p['small_head'],json.loads((ROOT/'round27/geometry-v1/segmentation.json').read_text())['staffs'][0],u*scale,True);rows.append({'scale':scale,'proof':proof})
(ROOT/'round27/clean-grace-flag-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps([(x['scale'],None if x['proof']is None else(x['proof']['accepted'],x['proof']['level'],x['proof']['scores'][0],x['proof']['margin']))for x in rows],indent=2))
