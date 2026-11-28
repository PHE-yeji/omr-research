"""Source-only diagnostic for one filled-head stem; no inferred duration edits."""
import cv2,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_backbone_values import stem,read
from source_clock import head_ink
from sloped_stacks import read as stack
from octave_lines import staff_lines
cache=ROOT/'round20/first-inference/page-04';case=ROOT/'round20/first-inference/baseline/page-04'
s=json.loads((cache/'augmented-segmentation.json').read_text());b=json.loads((cache/'beam-graph.json').read_text());gray=cv2.imread(str(case/'source.png'),0)
h=s['heads'][177];staff=s['staffs'][1];u=b['unit'];ss=stem(gray,h,u,True)
result={'head':h,'unit':u,'head_ink':head_ink(gray,{'head':h},u),'stem':ss,'quarter_read':read(gray,h,staff,u,True,'quarter',0),'companion_beams':[v for v in b['beams']if any(z['head_id']==185 for a in v['attacks']for z in a['heads'])]}
if ss:
    result['stack']=stack(gray,ss['x'],ss['free_y'],0,u)
    x=ss['x'];fy=ss['free_y'];xa,xb=sorted([round(x+.2*u),round(x+.95*u)]);ya,yb=sorted([round(fy-.25*u),round(fy+2.3*u)])
    p=(gray[ya:yb,xa:xb]<140).astype('uint8')
    for y in staff_lines(staff,x):
        a=max(0,round(y-.12*u)-ya);c=min(p.shape[0],round(y+.12*u)+1-ya)
        if c>a:p[a:c]=0
    result['flag_patch']={'box':[xa,ya,xb,yb],'max_distance':float(cv2.distanceTransform(p,cv2.DIST_L2,3).max()),'threshold':.12*u}
(ROOT/'round24/held-stem-diagnostic.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items()if k!='companion_beams'},indent=2))
print('companion beams',len(result['companion_beams']))
