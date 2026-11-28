"""Source-only next-step diagnosis; owning recognition pipeline unchanged."""
import json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_competing_staff_shapes import measured_lines,read as shapes
from source_mixed_lobes import fit
from source_extended_stem import stem
from octave_lines import staff_lines
OUT=ROOT/'round59/remaining-head-diagnosis';OUT.mkdir(exist_ok=False)
m=json.loads((ROOT/'round58/actual-complete-schumann/manifest.json').read_text());r=m['pages'][0];stage=Path(r['candidate_before_complete_lane']).parent;case=Path(r['case']);seg=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];g=cv2.imread(str(case/'source.png'),0);records=[]
for hid in [165,169,174,180,181,182,188,212]:
    h=seg['heads'][hid];x,y=h['center'];si=min([2,3],key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));staff=seg['staffs'][si];predicted=staff_lines(staff,x);evidence=[]
    for sy in predicted:
        xa,xb=max(0,round(x-5*u)),min(g.shape[1],round(x+5*u));ya,yb=max(0,round(sy-.4*u)),min(g.shape[0],round(sy+.4*u)+1);counts=np.sum(g[ya:yb,xa:xb]<140,axis=1);evidence.append({'predicted_y':sy,'actual_max_support':int(counts.max()),'required_long_support':6*u,'rows_at85percent_max':[ya+int(j)for j in np.flatnonzero(counts>=.85*counts.max())]})
    q={'head_id':hid,'head':h,'staff_index':si,'unit':u,'predicted_lines':predicted,'long_line_searches':evidence,'measured_lines':measured_lines(g,h,staff,u),'measured_line_shapes':shapes(g,h,staff,u),'predicted_line_shapes':fit(g,h,staff,u),'stems':[s for up in[True,False]if(s:=stem(g,h,u,up))is not None]};records.append(q);Image.fromarray(g).crop((round(x-5.5*u),round(min(predicted[0],y)-2*u),round(x+5.5*u),round(max(predicted[-1],y)+2*u))).save(OUT/f'h{hid}.png')
(OUT/'results.json').write_text(json.dumps({'rows':records,'reference_used':False,'candidate_not_modified':True},indent=2));print(json.dumps([{'head':r['head_id'],'center':r['head']['center'],'staff_index':r['staff_index'],'ruler':r['measured_lines']is not None,'fits':[(p['kind'],round(p['iou'],3),p['accepted'])for p in r['predicted_line_shapes']]}for r in records],indent=2))
