import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm')]
import tuplet_digits as td
p=json.loads((ROOT/'round56/source-controls-0/m10_printed_tuplet.json').read_text())
q=next(q for q in p['proposals']if q['measure']==10)
b=q['source_full_beam_groups'][0]['source_rail_group'];u=q['unit']
g=cv2.imread(p['inference_inputs']['image'],0)
_,labels,stats,centres=cv2.connectedComponentsWithStats((g<130).astype(np.uint8))
x=(b['x_start']+b['x_end'])/2;y=b['slope']*x+b['intercept']
near=[]
for i,(box,c)in enumerate(zip(stats,centres)):
    xx,yy,w,h,area=map(int,box)
    if xx<x+3*u and xx+w>x-3*u and yy<y+3*u and yy+h>y-4*u:
        near.append({'label':i,'box':box.tolist(),'center':c.tolist()})
out={'unit':u,'beam':b,'group_results':q['source_full_beam_groups'],
     'detected':td.detect(g,{'unit':u,'beams':[b]}),
     'detached':td.detached_candidates(g,b,u,td.templates(),'up'),'components':near}
(ROOT/'round56/printed-digit-diagnosis.json').write_text(json.dumps(out,indent=2))
print(json.dumps({'unit':u,'beam':b,'components':near,'detected':[{k:v for k,v in r.items()if k!='classification'}|{'class':{k:v for k,v in r['classification'].items()if k!='scores'}}for r in out['detected']],'detached':[{k:v for k,v in r.items()if k!='classification'}|{'class':{k:v for k,v in r['classification'].items()if k!='scores'}}for r in out['detached']]},indent=2))
cv2.imwrite(str(ROOT/'round56/printed-digit-failure-crop-v2.png'),g[round(y-4*u):round(y+2*u),round(b['x_start']-u):round(b['x_end']+u)])
