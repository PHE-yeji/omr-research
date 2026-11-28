"""Source-only disjoint whole and filled noteheads inside one wide blob."""
import functools
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from source_backbone_values import stem
ROOT=Path(__file__).resolve().parents[1]
@functools.lru_cache(maxsize=16)
def templates(u):
    rows=[]
    for name in['Bravura.otf','Leland.otf','MScore.otf']:
        for scale in[.75,.8,.85,.9,.95,1,1.05,1.1,1.15]:
            font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*u*scale))
            for code,kind in[(0xe0a2,'whole'),(0xe0a3,'half'),(0xe0a4,'filled')]:
                im=Image.new('L',(150,150),255);ImageDraw.Draw(im).text((30,70),chr(code),font=font,fill=0,anchor='ls');t=(np.asarray(im)<140).astype('float32');yy,xx=np.where(t);t=t[yy.min():yy.max()+1,xx.min():xx.max()+1];rows.append({'kind':kind,'font':name,'scale':scale,'ink':t})
    return rows
def read(gray,blob,u):
    x,y=blob['center'];w,h=blob['size']
    if not 1.7*u<w<4*u or not .5*u<h<1.4*u:return None
    xa,xb=max(0,round(x-2.2*u)),min(gray.shape[1],round(x+2.2*u));ya,yb=max(0,round(y-u)),min(gray.shape[0],round(y+u));actual=(gray[ya:yb,xa:xb]<140).astype('float32');rows=[]
    for t in templates(round(u,1)):
        a=t['ink'];hh,ww=a.shape
        if hh>actual.shape[0]or ww>actual.shape[1]:continue
        inter=cv2.matchTemplate(actual,a,cv2.TM_CCORR);count=cv2.matchTemplate(actual,np.ones_like(a),cv2.TM_CCORR);scores=inter/np.maximum(1,a.sum()+count-inter);cy,cx=np.indices(scores.shape);cx+=xa+ww//2;cy+=ya+hh//2;valid=(abs(cx-x)<1.5*u)&(abs(cy-y)<.4*u);py,px=np.where(valid)
        rows.extend({'kind':t['kind'],'font':t['font'],'scale':t['scale'],'center':[int(cx[yy,xx]),int(cy[yy,xx])],'size':[ww,hh],'iou':float(scores[yy,xx])}for yy,xx in zip(py,px))
    result=[]
    for kind in['whole','filled']:
        candidates=sorted([r for r in rows if r['kind']==kind],key=lambda r:r['iou'],reverse=True)
        if not candidates:return None
        best=candidates[0];rival=max((r['iou']for r in rows if r['kind']!=kind and np.hypot(*(np.array(r['center'])-best['center']))<.25*u),default=0);margin=best['iou']-rival
        if best['iou']<=.7 or margin<=.12:return None
        head={'center':best['center'],'size':best['size']};stems=[s for up in[True,False]if(s:=stem(gray,head,u,up))is not None]
        if(kind=='whole'and stems)or(kind=='filled'and len(stems)!=1):return None
        result.append({**best,'kind_margin':margin,'head':head,'actual_stems':stems})
    whole,filled=result;dx=abs(whole['center'][0]-filled['center'][0]);dy=abs(whole['center'][1]-filled['center'][1])
    if not .9*u<dx<2.2*u or dy>.3*u:return None
    # Their inner white/black bodies must not be one template explanation of
    # the same physical ink; source pixels in each center region are disjoint.
    if dx<(whole['size'][0]+filled['size'][0])/2-.2*u:return None
    return {'accepted':True,'bodies':result,'one_whole_without_stem_one_filled_with_single_stem':True,'same_physical_pitch_height':True,'source_box':[xa,ya,xb-xa,yb-ya],'source_pixels_not_modified':True,'model_pitch_or_note_count_used':False,'reference_used':False}
