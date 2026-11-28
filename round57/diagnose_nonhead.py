import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_competing_staff_shapes import measured_lines
from source_adjacent_whole import templates
from source_staff_grid_prefix import extend
from octave_lines import staff_lines
base=json.loads((ROOT/'round56/page1-clock-plan-v5.json').read_text());g=cv2.imread(base['inference_inputs']['image'],0);seg,_=extend(g,json.loads(Path(base['inference_inputs']['segmentation']).read_text()));u=base['proposals'][0]['unit'];head=seg['heads'][66];x,y=head['center'];si=min(range(len(seg['staffs'])),key=lambda i:abs(np.mean(staff_lines(seg['staffs'][i],x))-y));staff=seg['staffs'][si];ruler=measured_lines(g,head,staff,u)
xa,xb=round(x-3*u),round(x+3*u);ya,yb=round(y-2*u),round(y+2*u);ink=(g[ya:yb,xa:xb]<140).astype(np.uint8);valid=np.ones_like(ink)
for sy in ruler['lines']:
    lo=max(0,round(sy-.12*u)-ya);hi=min(valid.shape[0],round(sy+.12*u)+1-ya)
    if hi>lo:valid[lo:hi]=0
_,labels,stats,centres=cv2.connectedComponentsWithStats(ink*valid);components=[]
for i,(box,c)in enumerate(zip(stats[1:],centres[1:]),1):
    bx,by,w,h,area=map(int,box);components.append({'label':i,'box':[bx+xa,by+ya,w,h,area],'center':[float(c[0]+xa),float(c[1]+ya)]})
matches={}
for row in templates(round(u,1)):
    t=row['ink'];hh,ww=t.shape
    match=cv2.matchTemplate((ink*valid).astype(np.float32),t,cv2.TM_CCORR);mass=cv2.matchTemplate(valid.astype(np.float32),t,cv2.TM_CCORR);support=match/np.maximum(1,mass)
    yy,xx=np.indices(support.shape);cx=xx+xa+ww//2;cy=yy+ya+hh//2
    allowed=(abs(cx-x)<.75*u)&(abs(cy-y)<.75*u)&(mass>.3*t.sum());support[~allowed]=-1
    _,best,_,loc=cv2.minMaxLoc(support)
    if row['kind']not in matches or best>matches[row['kind']]['support']:
        matches[row['kind']]={k:v for k,v in row.items()if k!='ink'}|{'support':best,'box':[xa+loc[0],ya+loc[1],ww,hh]}
out={'unit':u,'head':head,'ruler':ruler,'components':components,'matches':matches,'source_image':base['inference_inputs']['image'],'segmentation':base['inference_inputs']['segmentation']};(ROOT/'round57/nonhead-diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2));cv2.imwrite(str(ROOT/'round57/nonhead-source.png'),g[ya:yb,xa:xb]);cv2.imwrite(str(ROOT/'round57/nonhead-clean.png'),255-255*ink*valid)
