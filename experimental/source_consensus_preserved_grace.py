"""Prove a reduced flagged source body before retaining an existing grace.

This cannot create or time a grace. The existing zero-duration node must stay
unchanged before its same-voice principal; source pitch/head/flag evidence is
only permission to exclude it from the ordinary measured lane inventory.
"""
import functools
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from source_crosschecked_staff_ruler import measured_lines
from source_scaled_flags import read as flags
ROOT=Path(__file__).resolve().parents[1]
@functools.lru_cache(maxsize=16)
def templates(u):
    bank=[]
    for name in ['Bravura.otf','Leland.otf','MScore.otf']:
        for scale in [.5,.55,.6,.65,.7,.75,.8,.85,.9,.95,1.,1.05,1.1,1.15]:
            font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*u*scale))
            for kind,code in [('whole',0xe0a2),('half',0xe0a3),('filled',0xe0a4)]:
                im=Image.new('L',(150,150),255);ImageDraw.Draw(im).text((30,70),chr(code),font=font,fill=0,anchor='ls');a=(np.asarray(im)<140).astype(np.float32);yy,xx=np.where(a);bank.append({'font':name,'scale':scale,'kind':kind,'ink':a[yy.min():yy.max()+1,xx.min():xx.max()+1]})
    return bank
def read(gray,head,staff,u):
    lines=measured_lines(gray,head,staff,u)
    if lines is None:return None
    hx,hy=head['center'];xa=max(0,round(hx-2*u));xb=min(gray.shape[1],round(hx+2*u));ya=max(0,round(hy-2*u));yb=min(gray.shape[0],round(hy+2*u));actual=(gray[ya:yb,xa:xb]<140).astype(np.float32);valid=np.ones_like(actual);fits=[]
    for sy in lines['lines']:
        lo=max(0,round(sy-.12*u)-ya);hi=min(len(valid),round(sy+.12*u)+1-ya)
        if hi>lo:valid[lo:hi]=0
    for row in templates(round(u,1)):
        t=row['ink'];h,w=t.shape
        if h>actual.shape[0]or w>actual.shape[1]:return None
        inter=cv2.matchTemplate(actual*valid,t,cv2.TM_CCORR);mass=cv2.matchTemplate(valid,t,cv2.TM_CCORR);count=cv2.matchTemplate(actual*valid,np.ones_like(t),cv2.TM_CCORR);score=inter/np.maximum(1,mass+count-inter);y,x=np.indices(score.shape);cx=x+xa+w//2;cy=y+ya+h//2;score[(abs(cx-hx)>.4*u)|(abs(cy-hy)>.4*u)|(mass<.3*t.sum())]=-1
        _,best,_,loc=cv2.minMaxLoc(score);fits.append({k:v for k,v in row.items()if k!='ink'}|{'iou':float(best),'center':[int(cx[loc[1],loc[0]]),int(cy[loc[1],loc[0]])],'size':[w,h]})
    fits.sort(key=lambda r:-r['iou']);best=fits[0];rival=max(r['iou']for r in fits if r['kind']!=best['kind']);normal=max(r['iou']for r in fits if r['scale']>=.95)
    if best['kind']!='filled'or best['scale']>.85 or best['iou']<=.8 or best['iou']-rival<=.12 or best['iou']-normal<=.12:return None
    evidence=[]
    for scale in [.5,.55,.6,.65,.7,.75,.8,.85]:
        for up in [True,False]:
            flag=flags(gray,head,staff,u*scale,up)
            if flag and flag['accepted']:evidence.append({'unit_scale':scale,'proof':flag})
    if not evidence or len({(e['proof']['level'],e['proof']['source_stem']['direction'])for e in evidence})!=1:return None
    flag=max(evidence,key=lambda e:e['proof']['iou']);level=flag['proof']['level']
    return {'accepted':True,'shape':best,'other_kind_best_iou':rival,'normal_size_best_iou':normal,'source_flag':flag,'written_type':{1:'eighth',2:'16th',3:'32nd',4:'64th'}[level],'reduced_body_and_flag_independently_proved':True,'actual_ruler':lines,'no_fixed_performance_duration_claimed':True,'cannot_create_grace_or_change_existing_node':True,'reference_used':False}
