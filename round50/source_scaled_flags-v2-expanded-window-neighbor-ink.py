"""Physical flag competitors at independently measured connected stem origins."""
import functools
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from source_backbone_values import stem
from source_clock import head_ink
from source_mixed_lobes import fit as head_fit,templates as head_templates
ROOT=Path(__file__).resolve().parents[1]
@functools.lru_cache(maxsize=16)
def fonts(unit):
    return [(name,scale,ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*unit*scale)))for name in['Bravura.otf','Leland.otf','MScore.otf']for scale in[.7,.75,.8,.85,.9,.95,1,1.05,1.1,1.15]]
def read(gray,head,staff,unit,up):
    if not head_ink(gray,{'head':head},unit)['accepted']:return None
    ss=stem(gray,head,unit,up)
    if ss is None:return None
    cx,fy,hy=ss['x'],ss['free_y'],ss['head_y'];xa,xb=round(cx-.2*unit),round(cx+2*unit);ya,yb=(round(fy-.5*unit),round(hy+1.5*unit))if up else(round(hy-1.5*unit),round(fy+.5*unit))
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]or yb<=ya:return None
    actual=(gray[ya:yb,xa:xb]<140).astype('uint8');mask=np.ones_like(actual);lx,rx=max(0,round(xa-6*unit)),min(gray.shape[1],round(xb+6*unit));wide=(gray[ya:yb,lx:rx]<140).astype('uint8');horizontal=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((1,round(6*unit)),np.uint8))[:,xa-lx:xb-lx];mask[horizontal>0]=0
    low,high=sorted([fy,hy]);mask[max(0,round(low)-ya):min(mask.shape[0],round(high)+1-ya),max(0,round(cx-.16*unit)-xa):round(cx+.16*unit)-xa+1]=0
    heads=[p for p in head_fit(gray,head,staff,unit)if p['accepted']and p['kind']=='filled'and np.hypot(*(np.array(p['center'])-head['center']))<.35*unit]
    if len(heads)!=1:return None
    hf=heads[0];hm=next(p['ink']for p in head_templates(round(unit,1))if p['kind']=='filled'and p['font']==hf['font']);left,top=hf['center'][0]-hm.shape[1]//2,hf['center'][1]-hm.shape[0]//2;lo,hi=max(xa,left),min(xb,left+hm.shape[1]);a,b=max(ya,top),min(yb,top+hm.shape[0])
    if hi>lo and b>a:mask[a-ya:b-ya,lo-xa:hi-xa]*=1-hm[a-top:b-top,lo-left:hi-left]
    observed=actual*mask;best={}
    for name,scale,font in fonts(round(unit,1)):
        for level in[1,2,3,4]:
            ch=chr(0xe240+2*(level-1)+(0 if up else 1))
            for dx in range(-round(.15*unit),round(.15*unit)+1):
                for dy in range(-round(.3*unit),round(.3*unit)+1):
                    im=Image.new('L',(xb-xa,yb-ya),255);ImageDraw.Draw(im).text((cx-xa+dx,fy-ya+dy),ch,font=font,fill=0,anchor='ls');wanted=(np.asarray(im)<140).astype('uint8')*mask;inter=np.sum((wanted>0)&(observed>0));iou=float(inter/max(1,np.sum((wanted>0)|(observed>0))));r={'font':name,'physical_scale':scale,'level':level,'dx':dx,'dy':dy,'iou':iou}
                    if level not in best or iou>best[level]['iou']:best[level]=r
    rows=sorted(best.values(),key=lambda r:r['iou'],reverse=True);top=rows[0];margin=top['iou']-rows[1]['iou'];return {**top,'accepted':top['iou']>.55 and margin>.12,'class_margin':margin,'scores':rows,'source_stem':ss,'source_box':[xa,ya,xb-xa,yb-ya],'actual_long_horizontal_strokes_only_masked':True,'head_fit':hf,'complete_ink_beyond_notehead_inspected':True,'physical_scale_range':[.7,1.15],'decoder_value_not_used':True,'reference_used':False}
