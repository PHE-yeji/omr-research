import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_competing_staff_shapes import read as shapes
from source_backbone_values import stem
from source_staff_grid_prefix import extend
from octave_lines import staff_lines
m=json.loads((ROOT/'round57/actual-complete-schumann/manifest.json').read_text())['pages'][0];case=Path(m['case']);stage=Path(m['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,_=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));u=json.loads((stage/'beam-graph.json').read_text())['unit'];out=[]
for hid in [117]:
 h=seg['heads'][hid];x,y=h['center'];si=min(range(len(seg['staffs'])),key=lambda i:abs(np.mean(staff_lines(seg['staffs'][i],x))-y));sh=shapes(g,h,seg['staffs'][si],u)[1];cx,cy=sh['center'];records=[]
 for dx in [-1,0,1]:
  for dy in [-2,-1,0,1,2]:
   hh={'center':[cx+dx,cy+dy],'size':sh['size']};ss=[s for up in [True,False]if(s:=stem(g,hh,u,up))is not None];records.append({'dx':dx,'dy':dy,'stems':ss})
 out.append({'head':hid,'shape':sh,'stem_candidates':records})
(ROOT/'round58/body-stem-diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
