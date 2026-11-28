import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round40';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_contested_support import roles
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round39/entrypoint-final';folder=run/'page-03';case=run/'baseline/page-03';gray=cv2.imread(str(case/'source.png'),0);seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];old=load(ROOT/'round36/unrepaired-source-inventory.json');result=[]
for label in [42,43,44]:
    rows=[]
    for r in old:
        if r['label']!=label:continue
        a=r['head_assignment'];v=roles(gray,a['head'],seg['staffs'][a['staff_index']],u)if a else[];rows.append({'ordinal':r['ordinal'],'token':r['token'],'model':r['model'],'assignment':a,'roles':v})
        print(json.dumps({'label':label,'ordinal':r['ordinal'],'token':r['token']['token_index'],'model':[r['model'][k]for k in ['staff','step','alter','octave','onset','duration']],'head':None if a is None else a['head_id'],'source':[(r['type'],r['up'])for r in v]}))
    coords=[r['assignment']['head']['center']for r in rows if r['assignment']];x0,y0=np.min(coords,axis=0);x1,y1=np.max(coords,axis=0);box=[max(0,round(x0-2*u)),max(0,round(y0-4*u)),min(gray.shape[1],round(x1+2*u)),min(gray.shape[0],round(y1+4*u))];xa,ya,xb,yb=box;cv2.imwrite(str(OUT/f'source{label}-next.png'),gray[ya:yb,xa:xb]);result.append({'label':label,'rows':rows,'crop_box':box,'candidate_not_modified':True})
(OUT/'next-source-inventory.json').write_text(json.dumps(result,indent=2))
