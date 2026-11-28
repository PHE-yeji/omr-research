"""Source-only geometry evidence for a tiny head proposal on a thick rail."""
import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from beam_graph import physical_line
C=ROOT/'round28/unseen-op62/first-inference/baseline/page-06';s=json.loads((C/'segmentation.json').read_text());a=json.loads((C/'candidate.octave-audit.json').read_text());u=a['spans'][0]['unit'];h=s['heads'][95];g=cv2.imread(str(C/'source.png'),0);x,y=h['center'];xa,xb=round(x-5*u),round(x+1.3*u);ya,yb=round(y-2*u),round(y+2*u);patch=(g[ya:yb,xa:xb]<130).astype('uint8')*255;lines=cv2.HoughLinesP(patch,1,np.pi/1800,threshold=round(2*u),minLineLength=round(3*u),maxLineGap=round(.1*u));rows=[]
if lines is not None:
    for x1,y1,x2,y2 in lines[:,0]:
        x1+=xa;x2+=xa;y1+=ya;y2+=ya
        if x1>x2:x1,x2,y1,y2=x2,x1,y2,y1
        if x2==x1:continue
        slope=(y2-y1)/(x2-x1);intercept=y1-slope*x1
        if abs(slope)>.4 or abs(slope*x+intercept-y)>.4*u:continue
        proof=physical_line((g<130).astype('uint8')*255,[x1,y1,x2,y2],u)
        if proof:rows.append({'line':[int(x1),int(y1),int(x2),int(y2)],'proof':proof,'source_head_distance_to_rail':float(abs(proof['slope']*x+proof['intercept']-y))})
(ROOT/'round28/unseen-octave-probe/beam-corner-evidence.json').write_text(json.dumps({'head':h,'unit':u,'actual_rails':rows,'recognition_output_changed':False},indent=2));print(json.dumps(rows[:3],indent=2))
