"""Independent source-only dot inventory and unique complete matching."""
import itertools
import json
import sys
from pathlib import Path

import cv2
import numpy as np

R=Path(__file__).resolve().parents[1];O=R/'round65';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from octave_lines import staff_lines
from source_crosschecked_staff_ruler import measured_lines

def read(gray,bodies,staff,u):
 heads=[b['head']for b in bodies];xa=round(min(h['center'][0]for h in heads)+.65*u);xb=round(max(h['center'][0]for h in heads)+2*u);ya=round(min(h['center'][1]for h in heads)-.9*u);yb=round(max(h['center'][1]for h in heads)+.9*u)
 if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return {'accepted':False,'reason':'dot_window_boundary'}
 ink=(gray[ya:yb,xa:xb]<130).astype('uint8');_,_,stats,centers=cv2.connectedComponentsWithStats(ink);dots=[]
 for(a,b,w,h,area),(cx,cy)in zip(stats[1:],centers[1:]):
  a,b,w,h,area=map(int,[a,b,w,h,area])
  if a==0 or b==0 or a+w>=ink.shape[1]or b+h>=ink.shape[0]:continue
  if .18*u<w<.55*u and .18*u<h<.55*u and .65<w/h<1.5 and area/(w*h)>.6:dots.append({'box':[xa+a,ya+b,w,h],'center':[xa+float(cx),ya+float(cy)],'area':area})
 rulers=[measured_lines(gray,h,staff,u)for h in heads]
 if any(q is None for q in rulers):return {'accepted':False,'reason':'actual_ruler_not_proved'}
 if not dots:return {'accepted':True,'assignments':[[]for h in heads],'dots':[],'unique_complete_projection':True,'reference_used':False}
 if len(dots)!=len(heads):return {'accepted':False,'reason':'no_supported_common_single_dot_inventory','dots':dots}
 options=[]
 for h,proof in zip(heads,rulers):
  x,y=h['center'];lines=proof['lines'];unit=proof['ruler_unit'];index=round((y-lines[0])/(unit/2))
  if abs((y-lines[0])/(unit/2)-index)>.3:return {'accepted':False,'reason':'head_off_actual_staff_lattice'}
  levels=[y]if index%2 else[y-unit/2,y+unit/2]
  options.append([i for i,d in enumerate(dots)if min(abs(d['center'][1]-level)for level in levels)<.25*unit and .65*unit<d['center'][0]-x<2*unit])
 matchings=[p for p in itertools.permutations(range(len(dots)))if all(j in options[i]for i,j in enumerate(p))]
 if len(matchings)!=1:return {'accepted':False,'reason':'complete_dot_matching_not_unique','options':options,'matchings':matchings,'dots':dots}
 return {'accepted':True,'assignments':[[dots[j]['box']]for j in matchings[0]],'dots':dots,'options':options,'complete_matching':matchings[0],'source_dot_count_not_from_xml':True,'no_dots_added_or_ignored':True,'line_heads_compete_both_adjacent_spaces':True,'unique_complete_projection':True,'reference_used':False}

if __name__=='__main__':
 load=lambda p:json.loads(Path(p).read_text());row=load(R/'round64/actual-complete-satie/manifest.json')['pages'][1];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg=load(stage/'augmented-segmentation.json');u=load(stage/'beam-graph.json')['unit'];trace=load(O/'retained-cluster-trace.json');records=[]
 for q in trace:
  proof=read(g,q['locals']['bodies'],seg['staffs'][0],u);records.append({'original_head_id':q['head_id'],'proof':proof})
 (O/'chord-dot-ownership-research.json').write_text(json.dumps(records,indent=2));print(json.dumps(records,indent=2))
