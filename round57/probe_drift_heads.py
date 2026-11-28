"""Source-only diagnosis of physical bars flagged by playback drift audit."""
import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_competing_staff_shapes import read as shapes
from source_staff_grid_prefix import extend
from source_backbone_values import stem
from source_quantized_clock import value
from octave_lines import staff_lines
m=json.loads((ROOT/'round56/actual-complete-schumann/manifest.json').read_text());row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,_=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));u=json.loads((stage/'beam-graph.json').read_text())['unit'];out=[]
for hid in [96,113,146,109,117,154]:
    h=seg['heads'][hid];x,y=h['center'];si=min(range(len(seg['staffs'])),key=lambda i:abs(np.mean(staff_lines(seg['staffs'][i],x))-y));staff=seg['staffs'][si]
    p={'head_id':hid,'head':h,'staff_index':si,'source_shapes':shapes(g,h,staff,u),'actual_stems':[ss for up in [True,False]if(ss:=stem(g,h,u,up))is not None],'source_value':value(g,h,staff,u)};out.append(p);cv2.imwrite(str(ROOT/f'round57/drift-head-{hid}.png'),g[round(y-4*u):round(y+4*u),round(x-3*u):round(x+3*u)])
(ROOT/'round57/drift-head-diagnosis.json').write_text(json.dumps({'source_only_diagnostic':True,'no_inference_edits':True,'heads':out},indent=2));print(json.dumps([{'head_id':p['head_id'],'size':p['head']['size'],'shape_scores':[(q['kind'],q['iou'],q['kind_margin'])for q in p['source_shapes']],'stem_count':len(p['actual_stems'])}for p in out],indent=2))
