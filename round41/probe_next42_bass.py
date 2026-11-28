import json
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round41';data=json.loads((OUT/'next-source42-typed-roles.json').read_text());r=next(r for r in data['rows']if r['ordinal']==207);h=r['head'];g=cv2.imread(str(ROOT/'round40/entrypoint-final/baseline/page-03/source.png'),0);u=json.loads((ROOT/'round40/entrypoint-final/page-03/beam-graph.json').read_text())['unit'];cx,cy=h['center'];half=h['size'][0]/2;rows=[]
for up in [True,False]:
    side=1 if up else-1
    for x in range(round(cx+side*half-.24*u),round(cx+side*half+.24*u)+1):
        miss=last=0
        for d in range(round(12*u)):
            y=round(cy+(-d if up else d))
            if not 0<=y<g.shape[0]or not 1<=x<g.shape[1]-1:break
            if np.any(g[y,x-1:x+2]<120):miss=0;last=d
            else:
                miss+=1
                if miss>max(1,round(.1*u)):break
        rows.append({'up':up,'x':x,'extent_pixels':last,'extent_spaces':last/u})
out={'head':h,'unit':u,'traces':rows,'longest':max(rows,key=lambda r:r['extent_pixels']),'candidate_not_modified':True};(OUT/'next-source42-bass-stem.json').write_text(json.dumps(out,indent=2));print(json.dumps(out['longest']));x,y=h['center'];xa,xb,ya,yb=round(x-2*u),min(g.shape[1],round(x+2*u)),round(y-u),round(y+4*u);cv2.imwrite(str(OUT/'next-source42-bass-stem.png'),cv2.resize(g[ya:yb,xa:xb],None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST))
