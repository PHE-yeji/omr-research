import json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_hollow_cluster_recovery import read
O=R/'round64';m=json.loads((R/'round63/actual-complete-satie/manifest.json').read_text());row=m['pages'][1];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];blob=seg['mask_core_recovery']['removed_invalid_heads'][0]['head'];last={}
def trace(frame,event,arg):
 if frame.f_code==read.__code__ and event=='return':
  d=frame.f_locals
  for k in ['holes','bodies','left','right','top','bottom','unowned','cx','cy','hole']:last[k]=d.get(k)
 return trace
sys.settrace(trace)
try:p=read(g,blob,seg['staffs'][0],u)
finally:sys.settrace(None)
(O/'last-cluster-execution.json').write_text(json.dumps({'proof':p,'locals':last},indent=2));print(json.dumps({'proof':p,'holes':[{'center':q['center'],'box':q['box'],'fits':len(q['fits'])}for q in last['holes']],'bodies':[q['head']for q in last['bodies']],'last_unowned_hole':last['hole']},indent=2))
