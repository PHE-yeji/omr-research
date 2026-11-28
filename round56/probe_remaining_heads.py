import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round56'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_competing_staff_shapes import read as shapes
from source_backbone_values import stem
from source_quantized_clock import value
from source_scaled_flags import read as flags
from octave_lines import staff_lines
source=json.loads((ROOT/'round55/whole-inventory-v1.json').read_text())[0];case=Path(source['case']);g=cv2.imread(str(case/'source.png'),0);seg=json.loads((ROOT/'round55/page1-extended-segmentation.json').read_text());u=source['unit'];out=[]
for hid in [66,189]:
    head=seg['heads'][hid];x,y=head['center'];si=min(range(len(seg['staffs'])),key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));staff=seg['staffs'][si];ss=[s for up in [True,False]if(s:=stem(g,head,u,up))is not None];out.append({'head_id':hid,'head':head,'staff':si,'stems':ss,'shapes':shapes(g,head,staff,u),'value':value(g,head,staff,u),'flags':[flags(g,head,staff,u,d)for d in [True,False]]});cv2.imwrite(str(ROOT/f'round56/head{hid}-source.png'),g[round(y-5*u):round(y+5*u),round(x-4*u):round(x+4*u)])
cv2.imwrite(str(ROOT/'round56/opening-system-source.png'),g[1500:1800,180:700]);(ROOT/'round56/remaining-heads.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
