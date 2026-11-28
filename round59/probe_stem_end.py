import json, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_backbone_values import stem,read as typed
from source_stem_role_values import read as values
from source_clock import head_ink
from source_shared_clock import source_dots
from source_fast_flags import read as flag
from sloped_stacks import read as stacks
from octave_lines import staff_lines
m=json.loads((ROOT/'round58/actual-complete-schumann/manifest.json').read_text());r=m['pages'][1]
stage=Path(r['candidate_before_complete_lane']).parent;case=Path(r['case'])
seg=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit']
g=cv2.imread(str(case/'source.png'),0);h=seg['heads'][67];staff=seg['staffs'][0]
out={'head':h,'unit':u,'head_ink':head_ink(g,{'head':h},u),'dots':source_dots(g,h,u),'stems':[]}
for up in [True,False]:
    s=stem(g,h,u,up)
    if s is None:continue
    q={'stem':s,'stack':stacks(g,s['x'],s['free_y'],0,u),
       'flag':flag(g,h,staff,u,up),'typed_quarter_dot':typed(g,h,staff,u,up,'quarter',1)}
    side=1 if up else -1;x=s['x'];fy=s['free_y'];xa,xb=sorted([round(x+side*.2*u),round(x+side*.95*u)])
    ya,yb=sorted([round(fy+(-.25 if up else .25)*u),round(fy+(2.3 if up else-2.3)*u)])
    patch=(g[ya:yb,xa:xb]<140).astype(np.uint8)
    for sy in staff_lines(staff,x):
        a=max(0,round(sy-.12*u)-ya);b=min(patch.shape[0],round(sy+.12*u)+1-ya)
        if b>a:patch[a:b]=0
    q.update(bare_hook_box=[xa,ya,xb,yb],hook_max_distance=float(cv2.distanceTransform(patch,cv2.DIST_L2,3).max()),hook_max_allowed=.12*u)
    out['stems'].append(q)
x,y=h['center'];Image.open(case/'source.png').crop((round(x-3*u),round(y-6*u),round(x+4*u),round(y+2*u))).resize((532,608)).save(ROOT/'round59/fermata-stem-source.png')
out['values']=values(g,h,staff,u)
(ROOT/'round59/stem-end-diagnosis-v1.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
