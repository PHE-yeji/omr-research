import functools,json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_competing_staff_shapes import measured_lines
from source_scaled_flags import read as flag
b=json.loads((ROOT/'round57/bar18-diagnosis.json').read_text());r=next(r for r in b['source']['rows']if r['id']=='h41');base=json.loads((ROOT/'round56/page1-clock-plan-v5.json').read_text());g=cv2.imread(base['inference_inputs']['image'],0);seg=json.loads(Path(base['inference_inputs']['segmentation']).read_text());u=base['proposals'][0]['unit'];h=r['head'];staff=seg['staffs'][r['staff_index']];lines=measured_lines(g,h,staff,u);x,y=h['center'];xa,xb=round(x-2*u),round(x+2*u);ya,yb=round(y-2*u),round(y+2*u);actual=(g[ya:yb,xa:xb]<140).astype(np.float32);valid=np.ones_like(actual)
for sy in lines['lines']:
    lo=max(0,round(sy-.12*u)-ya);hi=min(len(valid),round(sy+.12*u)+1-ya)
    if hi>lo:valid[lo:hi]=0
fits=[]
for name in ['Bravura.otf','Leland.otf','MScore.otf']:
 for scale in [.5,.55,.6,.65,.7,.75,.8,.85,.9,.95,1.,1.05,1.1,1.15]:
  font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*u*scale))
  for kind,code in [('whole',0xe0a2),('half',0xe0a3),('filled',0xe0a4)]:
   im=Image.new('L',(120,120),255);ImageDraw.Draw(im).text((30,60),chr(code),font=font,fill=0,anchor='ls');ink=(np.asarray(im)<140).astype(np.float32);yy,xx=np.where(ink);t=ink[yy.min():yy.max()+1,xx.min():xx.max()+1];hh,w=t.shape
   inter=cv2.matchTemplate(actual*valid,t,cv2.TM_CCORR);mass=cv2.matchTemplate(valid,t,cv2.TM_CCORR);count=cv2.matchTemplate(actual*valid,np.ones_like(t),cv2.TM_CCORR);score=inter/np.maximum(1,mass+count-inter);py,px=np.indices(score.shape);cx=px+xa+w//2;cy=py+ya+hh//2;score[(abs(cx-x)>.4*u)|(abs(cy-y)>.4*u)]=-1;_,best,_,loc=cv2.minMaxLoc(score);fits.append({'kind':kind,'font':name,'scale':scale,'iou':best,'center':[int(cx[loc[1],loc[0]]),int(cy[loc[1],loc[0]])],'size':[w,hh]})
fits.sort(key=lambda r:-r['iou']);out={'fits':fits,'flags':[]}
for scale in [.55,.6,.65,.7,.75,.8,1.]:
    v=flag(g,h,staff,u*scale,True);out['flags'].append({'scale':scale,'proof':v});print('flag',scale,None if v is None else{k:v[k]for k in ['accepted','iou','level','class_margin','physical_scale']},flush=True)
(ROOT/'round57/grace-shape-diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps(fits[:12],indent=2))
