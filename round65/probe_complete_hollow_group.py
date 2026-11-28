"""Research only: union adjacent tall segmentation proposals before reading."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

R=Path(__file__).resolve().parents[1];O=R/'round65';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from octave_lines import staff_lines

s=(O/'source_owned_hollow_cluster.py').read_text().replace('from octave_lines import staff_lines','from octave_lines import staff_lines\nfrom research_chord_dot_ownership import read as complete_dots')
old=" if any(b['dots']is None for b in bodies)or len({len(b['dots'])for b in bodies})!=1:return fail('source_dot_values_conflict')"
new=""" if any(b['dots']is None for b in bodies)or len({len(b['dots'])for b in bodies})!=1:
  dotproof=complete_dots(gray,bodies,staff,u)
  if not dotproof['accepted']:return fail('source_dot_values_conflict',complete_dot_inventory=dotproof)
  for body,dots in zip(bodies,dotproof['assignments']):body['dots']=dots;body['complete_dot_inventory']=dotproof"""
assert s.count(old)==1;s=s.replace(old,new);(O/'research_group_hollow_reader.py').write_text(s)
from research_group_hollow_reader import read

load=lambda p:json.loads(Path(p).read_text());row=load(R/'round64/actual-complete-satie/manifest.json')['pages'][1];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg=load(stage/'augmented-segmentation.json');u=load(stage/'beam-graph.json')['unit'];eligible=[(i,h)for i,h in enumerate(seg['heads'])if .5*u<h['size'][0]<2*u and 1.2*u<h['size'][1]<3*u];rows=[]
for j,(ai,a)in enumerate(eligible):
 for bi,b in eligible[j+1:]:
  if abs(a['center'][0]-b['center'][0])>.6*u:continue
  boxes=[[h['center'][0]-h['size'][0]/2,h['center'][1]-h['size'][1]/2,h['center'][0]+h['size'][0]/2,h['center'][1]+h['size'][1]/2]for h in[a,b]]
  if max(boxes[0][1],boxes[1][1])-min(boxes[0][3],boxes[1][3])>1.5*u:continue
  left,top=min(q[0]for q in boxes),min(q[1]for q in boxes);right,bottom=max(q[2]for q in boxes),max(q[3]for q in boxes);blob={'center':[(left+right)/2,(top+bottom)/2],'size':[right-left,bottom-top]};si=min(range(len(seg['staffs'])),key=lambda i:abs(np.mean(staff_lines(seg['staffs'][i],blob['center'][0]))-blob['center'][1]));proof=read(g,blob,seg['staffs'][si],u);rows.append({'original_proposal_ids':[ai,bi],'union_blob':blob,'proof':proof})
(O/'complete-hollow-group-research.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'ids':r['original_proposal_ids'],'accepted':r['proof']['accepted'],'reason':r['proof'].get('reason'),'heads':[(b['head']['center'],b['dots'])for b in r['proof'].get('bodies',[])]}for r in rows],indent=2))
