"""Source-only search-domain probe; owning ruler and candidates unchanged."""
import itertools,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from octave_lines import staff_lines
OUT=ROOT/'round60';OUT.mkdir(exist_ok=True)
m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];g=cv2.imread(str(case/'source.png'),0);records=[]
for hid in [165,169,174,180,181,182,188,212]:
 h=seg['heads'][hid];x,y=h['center'];si=min([2,3],key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));staff=seg['staffs'][si];searches=[]
 for width in [5,8,12,16]:
  candidates=[];lx,rx=max(0,round(x-width*u)),min(g.shape[1],round(x+width*u))
  for sy in staff_lines(staff,x):
   ya,yb=max(0,round(sy-.4*u)),min(g.shape[0],round(sy+.4*u)+1);p=np.sum(g[ya:yb,lx:rx]<140,axis=1);runs=[]
   for yy in np.flatnonzero(p>=.85*p.max()):
    if not runs or yy>runs[-1][-1]+1:runs.append([])
    runs[-1].append(int(yy))
   candidates.append([ya+float(np.mean(r))for r in runs if r[-1]-r[0]<=.3*u and max(p[j]for j in r)>=6*u])
  solutions=[]
  for values in itertools.product(*candidates):
   step,origin=np.polyfit(np.arange(5),values,1);error=max(abs(v-(origin+j*step))for j,v in enumerate(values))
   if not .9*u<step<1.1*u or error>.15*u:continue
   held=[]
   for omit in range(5):
    train=[j for j in range(5)if j!=omit];a,b=np.polyfit(train,[values[j]for j in train],1);held.append(abs(values[omit]-(a*omit+b)))
   if max(held)<=.15*u:solutions.append({'lines':values,'unit':step,'independent_errors':held})
  searches.append({'half_width_spaces':width,'candidates':candidates,'solutions':solutions})
 records.append({'head_id':hid,'head':h,'staff_index':si,'searches':searches})
(OUT/'wide-ruler-probe-v1.json').write_text(json.dumps({'rows':records,'reference_used':False,'inference_not_modified':True},indent=2));print(json.dumps([{'head_id':r['head_id'],'windows':[(s['half_width_spaces'],len(s['solutions']))for s in r['searches']]}for r in records],indent=2))
