import copy
import json
import sys
from pathlib import Path

import cv2

R=Path(__file__).resolve().parents[1];O=R/'round65/dot-research-controls-v2';O.mkdir(exist_ok=False);sys.path[:0]=[str(R/'round65'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from research_chord_dot_ownership import read
load=lambda p:json.loads(Path(p).read_text());row=load(R/'round64/actual-complete-satie/manifest.json')['pages'][1];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg=load(stage/'augmented-segmentation.json');u=load(stage/'beam-graph.json')['unit'];trace=load(R/'round65/retained-cluster-trace.json');bodies=trace[0]['locals']['bodies'];staff=seg['staffs'][0];p=read(g,bodies,staff,u);records=[]
def check(name,ok):
 records.append({'name':name,'passed':bool(ok)});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
check('two_actual_dots_unique_matching_on_original_lower_pair',p['accepted'] and len(p['dots'])==2 and len(set(p['complete_matching']))==2)
for i,d in enumerate(p['dots']):
 im=g.copy();x,y,w,h=d['box'];im[y:y+h,x:x+w]=255;q=read(im,bodies,staff,u);check('erase_one_dot_'+str(i)+'_vetoes_common_value',not q['accepted'])
im=g.copy()
for d in p['dots']:
 x,y,w,h=d['box'];im[y:y+h,x:x+w]=255
q=read(im,bodies,staff,u);check('erase_all_dots_reads_zero_not_cached_printed_value',q['accepted']and q['assignments']==[[],[]])
im=g.copy();cv2.circle(im,(671,520),4,0,-1);q=read(im,bodies,staff,u);check('extra_actual_dot_vetoes_common_value',not q['accepted'])
q=read(g,list(reversed(bodies)),staff,u);check('source_body_enumeration_order_does_not_change_ownership',q['accepted']and list(reversed(q['assignments']))==p['assignments'])
bad=copy.deepcopy(bodies);bad[0]['head']['center'][1]+=u/4;q=read(g,bad,staff,u);check('nonlattice_head_coordinate_veto',not q['accepted'])
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records,'research_only_not_integrated':True},indent=2))
