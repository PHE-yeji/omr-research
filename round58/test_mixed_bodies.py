import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_mixed_bodies import read
from source_staff_grid_prefix import extend
from octave_lines import staff_lines
m=json.loads((ROOT/'round57/actual-complete-schumann/manifest.json').read_text())['pages'][0];case=Path(m['case']);stage=Path(m['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,_=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));u=json.loads((stage/'beam-graph.json').read_text())['unit'];OUT=ROOT/'round58/mixed-controls-v2';OUT.mkdir(exist_ok=False);records=[]
def check(name,im,h,staff,expected):
    p=read(im,h,staff,u);passed=bool(p)==expected;records.append({'name':name,'passed':passed});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True)
    if not passed:cv2.imwrite(str(OUT/(name+'.png')),im);(OUT/(name+'.json')).write_text(json.dumps(p,indent=2))
    assert passed,name
for hid in [96,113,109,117]:
    h=seg['heads'][hid];x,y=h['center'];si=min(range(len(seg['staffs'])),key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));staff=seg['staffs'][si];check(f'h{hid}_positive',g,h,staff,True);p=read(g,h,staff,u)
    for b in p['bodies']:
        bx,by=b['head']['center'];im=g.copy();im[round(by-.45*u):round(by+.45*u),round(bx-.6*u):round(bx+.6*u)]=255;check(f'h{hid}_erase_{b["kind"]}',im,h,staff,False)
        s=b['actual_stems'][0];sy=s['head_y']+(-u if s['direction']=='up'else u);im=g.copy();im[round(sy-.25*u):round(sy+.25*u),round(s['x']-.2*u):round(s['x']+.2*u)+1]=255;check(f'h{hid}_break_{b["kind"]}_stem',im,h,staff,False)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
