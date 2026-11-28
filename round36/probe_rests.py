import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_rest_values import read
from octave_lines import staff_lines
data=json.loads((ROOT/'round36/source-clock-inventory.json').read_text());run=ROOT/'round34/unseen-new-work/first-inference';gray=cv2.imread(str(run/'baseline/page-01/source.png'),0);seg=json.loads((run/'page-01/augmented-segmentation.json').read_text());u=data['unit'];rows=[]
for r in data['rows']:
    assigned=[n['head']for n in r['assigned_notes']if n['head']];left=min(a['head']['center'][0]for a in assigned)-1.5*u;right=max(a['head']['center'][0]for a in assigned)+1.5*u;staffs=sorted({a['staff_index']for a in assigned})
    for si in staffs:
        ys=staff_lines(seg['staffs'][si],(left+right)/2);box=[left,ys[0]-3*u,right,ys[-1]+3*u];rests=read(gray,box,u);rows.append({'measure':r['wait']['measure'],'staff_index':si,'source_box':box,'accepted':[v for v in rests if v['accepted']]})
(ROOT/'round36/source-rest-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{**r,'accepted':[{k:v for k,v in x.items()if k!='scores'}for x in r['accepted']]}for r in rows],indent=2))
