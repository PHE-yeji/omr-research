"""Measure the rejected stem from source pixels without changing production."""
import json
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round40';r=json.loads((OUT/'next-source43-low-quarter.json').read_text());g=cv2.imread(str(ROOT/'round39/entrypoint-final/baseline/page-03/source.png'),0);h=r['head'];u=r['unit'];cx,cy=h['center'];w=h['size'][0];rows=[]
for up in [True,False]:
    side=1 if up else-1
    for x in range(round(cx+side*w/2-.24*u),round(cx+side*w/2+.24*u)+1):
        miss=last=0
        for d in range(round(12*u)):
            y=round(cy+(-d if up else d))
            if not 0<=y<g.shape[0]or not 1<=x<g.shape[1]-1:break
            if np.any(g[y,x-1:x+2]<120):miss=0;last=d
            else:
                miss+=1
                if miss>max(1,round(.1*u)):break
        rows.append({'up':up,'x':x,'connected_extent_pixels':last,'connected_extent_spaces':last/u,'rejected_by_existing_2_4_minimum':last/u<2.4})
result={'source_head':h,'unit':u,'all_physical_edge_traces':rows,'longest_down':max((p for p in rows if not p['up']),key=lambda p:p['connected_extent_pixels']),'candidate_not_modified':True,'quarter_value_not_yet_certified':True};(OUT/'next-source43-short-stem-trace.json').write_text(json.dumps(result,indent=2));print(json.dumps(result['longest_down']))
x,y=h['center'];cv2.imwrite(str(OUT/'next-source43-short-stem.png'),cv2.resize(g[round(y-.8*u):round(y+3*u),round(x-1.5*u):round(x+1.5*u)],None,fx=5,fy=5,interpolation=cv2.INTER_NEAREST))
