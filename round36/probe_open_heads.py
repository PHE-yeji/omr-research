import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_backbone_values import stem
from octave_lines import staff_lines
data=json.loads((ROOT/'round36/source-clock-inventory.json').read_text());run=ROOT/'round34/unseen-new-work/first-inference';gray=cv2.imread(str(run/'baseline/page-01/source.png'),0);seg=json.loads((run/'page-01/augmented-segmentation.json').read_text());u=data['unit'];rows=[]
for r in data['rows']:
    for n in r['assigned_notes']:
        if n['token']['rhythm']not in ['note_2','note_2.']:continue
        a=n['head'];h=a['head'];x,y=h['center'];box=[round(x-.9*u),round(y-.6*u),round(1.8*u),round(1.2*u)];xa,ya,w,hh=box;raw=(gray[ya:ya+hh,xa:xa+w]<140).astype('uint8')*255
        # Remove only long independently printed horizontal staff/ledger ink.
        wider=(gray[ya:ya+hh,max(0,round(x-3*u)):round(x+3*u)]<140).astype('uint8')*255;line=cv2.morphologyEx(wider,cv2.MORPH_OPEN,np.ones((1,round(2*u)),np.uint8));removed=[]
        for yy in range(len(line)):
            if np.count_nonzero(line[yy])>2*u:raw[yy]=0;removed.append(ya+yy)
        clean=cv2.morphologyEx(raw,cv2.MORPH_CLOSE,np.ones((3,1),np.uint8));contours,hierarchy=cv2.findContours(clean,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE);holes=[]
        if hierarchy is not None:
            for j,c in enumerate(contours):
                if hierarchy[0,j,3]>=0:holes.append({'area':cv2.contourArea(c),'box':list(map(int,cv2.boundingRect(c)))})
        path=ROOT/f"round36/openhead-{n['token']['token_index']}.png";cv2.imwrite(str(path),clean)
        rows.append({'token':n['token']['token_index'],'head':h,'box':box,'stems':[s for up in [True,False]if(s:=stem(gray,h,u,up))is not None],'holes':holes,'removed_rows':removed,'image':str(path)})
(ROOT/'round36/open-head-probe.json').write_text(json.dumps({'unit':u,'rows':rows},indent=2));print(json.dumps({'unit':u,'rows':rows},indent=2))
