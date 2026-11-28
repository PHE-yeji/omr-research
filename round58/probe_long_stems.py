import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];m=json.loads((ROOT/'round57/actual-complete-schumann/manifest.json').read_text())['pages'][0];g=cv2.imread(str(Path(m['case'])/'source.png'),0);data=json.loads((ROOT/'round58/role-diagnosis.json').read_text());u=19.205557600294412;out=[]
heads=[('h113-filled',next(b for r in data if r['head_id']==113 for b in r['bodies']if b['shape']['kind']=='filled')['head']),('h117-filled',next(b for r in data if r['head_id']==117 for b in r['bodies']if b['shape']['kind']=='filled')['head'])]
seg=json.loads((Path(m['candidate_before_complete_lane']).parent/'augmented-segmentation.json').read_text())
heads +=[(f'h{i}',seg['heads'][i])for i in [126,144,146,154]]
for name,h in heads:
 cx,cy=h['center'];half=h['size'][0]/2;records=[]
 for up in [True,False]:
  side=1 if up else-1
  for x in range(round(cx+side*half-.24*u),round(cx+side*half+.24*u)+1):
   miss=last=0
   for d in range(round(36*u)):
    y=round(cy+(-d if up else d))
    if not 0<=y<g.shape[0]or not 1<=x<g.shape[1]-1:break
    if np.any(g[y,x-1:x+2]<120):miss=0;last=d
    else:
     miss+=1
     if miss>max(1,round(.1*u)):break
   if last>2.4*u:
    ys=np.arange(round(min(cy,cy+(-last if up else last))),round(max(cy,cy+(-last if up else last)))+1);support=np.any(g[ys,x-1:x+2]<120,axis=1).mean();records.append({'x':x,'length':last/u,'free_y':cy+(-last if up else last),'support':float(support),'direction':'up'if up else'down'})
 out.append({'id':name,'head':h,'raw_stems':records})
(ROOT/'round58/long-stem-diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
