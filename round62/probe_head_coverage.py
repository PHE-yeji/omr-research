import json,sys
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from octave_lines import staff_lines
from source_staff_grid_prefix import extend
O=R/'round62';m=json.loads((R/'round61/new-work-satie/first-inference/manifest.json').read_text());rows=[]
for row in m['pages']:
 case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,prefix=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));old=json.loads((case/'segmentation.json').read_text());diagnosis=json.loads((O/'remaining-note-source-diagnosis.json').read_text())
 for d in diagnosis:
  if d['page']!=row['page']:continue
  si=d['staff_indices'][0];inventory=json.loads((O/'ordinary-inventory'/f'page{row["page"]}.json').read_text());cc=[c for c in inventory['candidates']if c['staff_indices']==d['staff_indices']];votes=[p['point'][0]for p in d['baseline_tokens']if p['point']];mid=np.mean(votes);c=next(c for c in cc if c['barlines'][0]['x']<mid<c['barlines'][1]['x']);lb,rb=c['barlines'];unit=json.loads((stage/'beam-graph.json').read_text())['unit'];out={}
  for label,sg in [('original_segmentation',old),('augmented_segmentation',seg)]:
   found=[]
   for j,h in enumerate(sg['heads']):
    x,y=h['center'];st=seg['staffs'][si];lower=seg['staffs'][si+1]
    if lb['x']<x<rb['x']and staff_lines(st,x)[0]-5*unit<y<staff_lines(lower,x)[-1]+5*unit:
     nearest=min([si,si+1],key=lambda k:abs(np.mean(staff_lines(seg['staffs'][k],x))-y));ys=staff_lines(seg['staffs'][nearest],x);found.append({'id':j,'head':h,'nearest_staff':nearest,'within_five_space_cutoff':ys[0]-5*unit<y<ys[-1]+5*unit})
   out[label]=found
  rows.append({'measure':d['measure'],'unit':unit,'staffs':[{'index':k,'lines':staff_lines(seg['staffs'][k],mid)}for k in [si,si+1]],'coverage':out,'inventory':c})
(O/'head-coverage-diagnosis.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{k:v for k,v in q.items()if k!='inventory'}for q in rows],indent=2))
