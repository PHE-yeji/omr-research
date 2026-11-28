"""Read source rest ink while masking only separately proved note bodies.

Competing SMuFL accidentals, heads and flags remain in the template bank.
Decoder rest TYPE is never used. A candidate must retain substantial visible
template ink outside the other-note mask, with absolute fit and class margin.
"""
import functools,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'rhythm'))
from source_rest_values import RESTS,COMPETING
@functools.lru_cache(maxsize=8)
def bank(unit):
    rows=[]
    for filename in ['Bravura.otf','Leland.otf']:
        font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/filename),round(4*unit))
        for code,kind in {**RESTS,**COMPETING}.items():
            im=Image.new('L',(180,230),255);draw=ImageDraw.Draw(im);box=draw.textbbox((0,0),chr(code),font=font);draw.text((20-box[0],20-box[1]),chr(code),font=font,fill=0);ink=(np.asarray(im)<140).astype('float32');yy,xx=np.where(ink)
            if not len(xx):continue
            raw=ink[yy.min():yy.max()+1,xx.min():xx.max()+1]
            for scale in [.95,1,1.05]:
                t=cv2.resize(raw,None,fx=scale,fy=scale,interpolation=cv2.INTER_NEAREST);rows.append({'kind':kind,'font':filename,'scale':scale,'ink':t})
    return rows
def read(gray,point,unit,proved_notes):
    x,y=point;xa,xb=max(0,round(x-2.2*unit)),min(gray.shape[1],round(x+2.2*unit));ya,yb=max(0,round(y-5*unit)),min(gray.shape[0],round(y+5*unit));ink=(gray[ya:yb,xa:xb]<140).astype('uint8')*255
    horizontal=cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((1,max(3,round(3*unit))),np.uint8));clean=(cv2.subtract(ink,horizontal)>0).astype('float32');valid=np.ones_like(clean)
    masked=[]
    for proof in proved_notes:
        h=proof['head'];cx,cy=h['center'];a,b,c,d=round(cx-.7*unit),round(cy-.45*unit),round(cx+.7*unit),round(cy+.45*unit)
        ax,bx,ay,by=max(0,a-xa),min(xb-xa,c-xa+1),max(0,b-ya),min(yb-ya,d-ya+1)
        if bx>ax and by>ay:valid[ay:by,ax:bx]=0;masked.append([a,b,c-a+1,d-b+1])
        stem=proof.get('stem')
        if stem:
            cx=stem['x'];lo,hi=sorted([stem['head_y'],stem['free_y']]);a,b,c,d=round(cx-.16*unit),round(lo),round(cx+.16*unit),round(hi)
            ax,bx,ay,by=max(0,a-xa),min(xb-xa,c-xa+1),max(0,b-ya),min(yb-ya,d-ya+1)
            if bx>ax and by>ay:valid[ay:by,ax:bx]=0
    actual=clean*valid;best={}
    for row in bank(round(unit,1)):
        t=row['ink'];hh,ww=t.shape
        if hh>actual.shape[0]or ww>actual.shape[1]:continue
        intersection=cv2.matchTemplate(actual,t,cv2.TM_CCORR);visible=cv2.matchTemplate(valid,t,cv2.TM_CCORR);actual_count=cv2.matchTemplate(actual,np.ones_like(t),cv2.TM_CCORR);iou=intersection/np.maximum(1,visible+actual_count-intersection);visibility=visible/max(1,float(t.sum()))
        # The printed glyph centre may be displaced vertically in attention;
        # only hypotheses anchored near the token's source x are eligible.
        xx=np.arange(iou.shape[1])+xa+ww/2;allowed=np.abs(xx-x)<1.2*unit;iou[:,~allowed]=-1;iou[visibility<.7]=-1
        _,score,_,position=cv2.minMaxLoc(iou);px,py=position
        r={'kind':row['kind'],'font':row['font'],'scale':row['scale'],'iou':float(score),'visible_template_fraction':float(visibility[py,px]),'box':[int(xa+px),int(ya+py),int(ww),int(hh)]}
        if r['kind']not in best or r['iou']>best[r['kind']]['iou']:best[r['kind']]=r
    rows=sorted(best.values(),key=lambda r:r['iou'],reverse=True)
    if not rows:return {'accepted':False,'reason':'no_template_candidates'}
    top=rows[0];margin=top['iou']-rows[1]['iou'];accepted=not top['kind'].startswith('symbol:')and top['iou']>.5 and margin>.1 and top['visible_template_fraction']<.95
    return {**top,'accepted':accepted,'class_margin':margin,'all_classes':rows,'source_search_box':[xa,ya,xb-xa,yb-ya],'other_note_masks':masked,'minimum_visible_template_fraction':.7,'generic_fonts_only':True,'reference_used':False,'decoder_type_not_used':True}
