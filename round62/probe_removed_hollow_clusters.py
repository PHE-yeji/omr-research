"""Read-only exploration: independently fit actual holes in removed tall blobs."""
import json,sys
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_consensus_staff_shapes import read as shapes
from source_extended_stem import stem
from octave_lines import staff_lines
O=R/'round62';m=json.loads((R/'round61/new-work-satie/first-inference/manifest.json').read_text());rows=[]
for page in m['pages']:
 case=Path(page['case']);stage=Path(page['candidate_before_complete_lane']).parent;sg=json.loads((stage/'augmented-segmentation.json').read_text());g=cv2.imread(str(case/'source.png'),0);u=json.loads((stage/'beam-graph.json').read_text())['unit']
 for removed in sg.get('mask_core_recovery',{}).get('removed_invalid_heads',[]):
  blob=removed['head'];x,y=blob['center'];w,h=blob['size']
  if not .4*u<w<2*u or not 1.5*u<h<5*u:continue
  si=min(range(len(sg['staffs'])),key=lambda i:abs(np.mean(staff_lines(sg['staffs'][i],x))-y));xa,xb=max(0,round(x-w/2-u)),min(g.shape[1],round(x+w/2+u));ya,yb=max(0,round(y-h/2-u)),min(g.shape[0],round(y+h/2+u));ink=(g[ya:yb,xa:xb]<150).astype('uint8');n,lab,stats,centers=cv2.connectedComponentsWithStats(1-ink);holes=[];fitted=[]
  for k in range(1,n):
   a,b,ww,hh,area=map(int,stats[k]);cx,cy=centers[k];cx+=xa;cy+=ya
   if a==0 or b==0 or a+ww==ink.shape[1]or b+hh==ink.shape[0]or not .1*u<ww<1.1*u or not .1*u<hh<.9*u or area<.03*u*u:continue
   head={'center':[cx,cy],'size':[u,.8*u]};q=[q for q in shapes(g,head,sg['staffs'][si],u)if q['accepted']and q['kind']=='half'and np.hypot(*(np.array(q['center'])-head['center']))<.45*u];holes.append({'center':[cx,cy],'box':[xa+a,ya+b,ww,hh],'area':area,'fits':q})
   if len(q)==1 and not any(np.hypot(*(np.array(q[0]['center'])-b['center']))<.4*u for b in fitted):fitted.append(q[0])
  rows.append({'page':page['page'],'removed':removed,'staff_index':si,'holes':holes,'positive_unique_hollow_bodies':fitted,'reference_used':False,'inference_not_changed':True})
(O/'removed-hollow-cluster-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'page':q['page'],'old_id':q['removed']['old_id'],'blob':q['removed']['head'],'holes':len(q['holes']),'positive_hollow_centers':[p['center']for p in q['positive_unique_hollow_bodies']]}for q in rows],indent=2))
