"""Read-only stem ownership evidence for independently recovered hollow fits."""
import json,sys
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_extended_stem import stem
from source_consensus_ruler_pitch import read as pitch
from source_small_clef_context import build as clefs,at
from source_shared_clock import source_dots
O=R/'round62';rows=json.loads((O/'removed-hollow-cluster-probe.json').read_text());m=json.loads((R/'round61/new-work-satie/first-inference/manifest.json').read_text());cache={};result=[]
for row in rows:
 page=row['page']
 if page not in cache:
  q=m['pages'][page-1];case=Path(q['case']);stage=Path(q['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];ctx=clefs(g,seg,json.loads((case/'tokens.json').read_text()));cache[page]=(g,seg,u,ctx)
 g,seg,u,ctx=cache[page];bodies=[]
 for shape in row['positive_unique_hollow_bodies']:
  head={'center':shape['center'],'size':shape['size']};stems=[q for up in [True,False]if(q:=stem(g,head,u,up))is not None];cp=at(ctx,row['staff_index'],head['center'][0]);geo=pitch(g,head,seg['staffs'][row['staff_index']],cp[0],u,shape)if cp else None;bodies.append({'head':head,'actual_stems':stems,'source_pitch_geometry':geo,'source_dots':source_dots(g,head,u)})
 owners=[]
 for body in bodies:
  x,y=body['head']['center'];options=[]
  for peer in bodies:
   for s in peer['actual_stems']:
    up=s['direction']=='up';expected=x+(1 if up else-1)*body['head']['size'][0]/2
    if abs(s['x']-expected)>.25*u:continue
    lo,hi=sorted([peer['head']['center'][1],y]);support=float(np.mean([np.any(g[yy,round(s['x'])-1:round(s['x'])+2]<140)for yy in range(round(lo),round(hi)+1)]))
    if support<.98 or(up and not s['free_y']<y)or(not up and not y<s['free_y']):continue
    options.append({'direction':s['direction'],'x':s['x'],'free_y':s['free_y'],'path_support':support})
  owners.append({'head':body['head'],'candidate_shared_stems':options})
 result.append({'page':page,'old_head_id':row['removed']['old_id'],'bodies':bodies,'shared_stem_candidates':owners,'source_only_diagnostic_not_correction':True})
(O/'hollow-cluster-stem-probe.json').write_text(json.dumps(result,indent=2));print(json.dumps([{'page':q['page'],'old_head_id':q['old_head_id'],'head_count':len(q['bodies']),'all_pitch_proved':all(b['source_pitch_geometry']is not None for b in q['bodies']),'shared_stem_choice_counts':[len(v['candidate_shared_stems'])for v in q['shared_stem_candidates']]}for q in result],indent=2))
