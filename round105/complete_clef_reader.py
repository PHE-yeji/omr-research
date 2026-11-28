"""Complete clef reader, versioned from rhythm/source_small_clef_context.py.

Reconnect the full height of masked staff rows before testing whether a
candidate covers an entire connected glyph, so fragments do not compete as
independent percussion clefs. Generic templates and acceptance gates remain.
"""
from pathlib import Path
import sys
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'rhythm'))
from source_small_clef_context import templates
from octave_lines import staff_lines

def read_complete(gray,staff,point):
    x,y=point;ys=staff_lines(staff,x);unit=float(np.mean(np.diff(ys)));xa=max(0,round(x-3.8*unit));xb=min(gray.shape[1],round(x+3.8*unit));ya=max(0,round(ys[0]-4*unit));yb=min(gray.shape[0],round(ys[-1]+4*unit));ink=(gray[ya:yb,xa:xb]<140).astype('float32');valid=np.ones_like(ink)
    # Staff rows are independently supplied by five-line geometry. Mask
    # only the narrow true staff line pixels, in both source and template.
    for col in range(ink.shape[1]):
        for sy in staff_lines(staff,xa+col):
            lo,hi=max(0,round(sy-.12*unit)-ya),min(ink.shape[0],round(sy+.12*unit)+1-ya)
            if hi>lo:valid[lo:hi,col]=0
    actual=ink*valid;best={};connected=cv2.morphologyEx((actual>0).astype('uint8'),cv2.MORPH_CLOSE,np.ones((max(2,round(.35*unit)),1),np.uint8));_,component_labels,component_boxes,_=cv2.connectedComponentsWithStats(connected)
    for row in templates(round(unit,1)):
        t=row['ink'];h,w=t.shape
        if h>actual.shape[0]or w>actual.shape[1]:continue
        inter=cv2.matchTemplate(actual,t,cv2.TM_CCORR);expected=cv2.matchTemplate(valid,t,cv2.TM_CCORR);observed=cv2.matchTemplate(actual,np.ones_like(t),cv2.TM_CCORR)
        # All classes must explain the complete surrounding glyph. A tiny
        # percussion candidate cannot win by matching only the F-clef dots
        # while ignoring the adjacent connected bass-clef body.
        pxmargin,pymargin=round(.8*unit),round(.2*unit);padded=np.pad(actual,((pymargin,pymargin),(pxmargin,pxmargin)));surround=cv2.matchTemplate(padded,np.ones((h+2*pymargin,w+2*pxmargin),np.float32),cv2.TM_CCORR);unexplained=np.maximum(0,surround-observed);score=inter/np.maximum(1,expected+observed-inter+unexplained)
        if row['mandatory_extra'].sum()>0:
            extra=row['mandatory_extra'];support=cv2.matchTemplate(actual,extra,cv2.TM_CCORR)/np.maximum(1,cv2.matchTemplate(valid,extra,cv2.TM_CCORR));score[support<.55]=-1
        for line in range(1,6):
            origin=ys[5-line];top=origin+row['top_from_origin'];a,b=max(0,round(top-.25*unit)-ya),min(score.shape[0],round(top+.25*unit)-ya+1)
            if b<=a:continue
            cropped=score[a:b].copy();xx=np.arange(cropped.shape[1])+xa+w/2;cropped[:,np.abs(xx-x)>2*unit]=-1;_,fit,_,position=cv2.minMaxLoc(cropped);px,py=position;py+=a
            fragment=False
            for label,(cx,cy,cw,ch,area)in enumerate(component_boxes[1:],1):
                if area<.15*unit*unit:continue
                left,right,top,bottom=max(px,int(cx)),min(px+w,int(cx+cw)),max(py,int(cy)),min(py+h,int(cy+ch))
                if left>=right or top>=bottom:continue
                if np.count_nonzero(component_labels[top:bottom,left:right]==label)<.05*unit*unit:continue
                if cx<px-.3*unit or cy<py-.3*unit or cx+cw>px+w+.3*unit or cy+ch>py+h+.3*unit:fragment=True;break
            if fragment:continue
            r={k:v for k,v in row.items()if k not in ['ink','mandatory_extra']};r.update(line=line,iou=float(fit),box=[xa+px,ya+py,w,h],origin_y=origin,actual_top_error_spaces=abs(ya+py-(origin+row['top_from_origin']))/unit,octave_variant_requires_independent_extra_ink=True,complete_connected_glyph_component_required=True)
            key=(r['sign'],line,r['octave_change'])
            if key not in best or fit>best[key]['iou']:best[key]=r
    ranks=sorted(best.values(),key=lambda r:r['iou'],reverse=True)
    if len(ranks)<2:return {'accepted':False,'reason':'insufficient_competing_complete_clef_templates'}
    top=ranks[0];margin=top['iou']-ranks[1]['iou'];accepted=top['sign']in ['G','F','C']and top['iou']>.45 and margin>.12
    return {**top,'accepted':accepted,'margin':margin,'runners_up':ranks[1:4],'source_search_box':[xa,ya,xb-xa,yb-ya],'unit':unit,'classification_uses_decoder_sign':False,'generic_fonts_only':True,'reference_used':False}
