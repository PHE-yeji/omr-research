import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from dual_stem_values import trace
from octave_lines import staff_lines
folder=ROOT/'round17/op27-full-entry';gray=cv2.imread(str(folder/'baseline/page-04/source.png'),0);s=json.loads((folder/'page-04/augmented-segmentation.json').read_text());b=json.loads((folder/'page-04/beam-graph.json').read_text());u=b['unit'];h=s['heads'][71]
print('head',h,'unit',u)
up=trace(gray,h,u,True);down=trace(gray,h,u,False);print('stems',up,down)
if up:
    xa=round(up['x']+.2*u);xb=round(up['x']+.95*u);ya=round(up['free_y']-.25*u);yb=round(up['free_y']+2.3*u);patch=(gray[ya:yb,xa:xb]<140).astype(np.uint8)
    for sy in staff_lines(s['staffs'][7],up['x']):
        a=max(0,round(sy-.12*u)-ya);z=min(patch.shape[0],round(sy+.12*u)+1-ya)
        if z>a:patch[a:z]=0
    print('flag-side',float(np.mean(patch)),[xa,ya,xb,yb]);cv2.imwrite(str(ROOT/'round18/sustain-crop.png'),gray[round(h['center'][1]-5*u):round(h['center'][1]+5*u),round(h['center'][0]-2*u):round(h['center'][0]+3*u)])
