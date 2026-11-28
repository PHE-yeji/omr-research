"""Read flags at physical scale and actual stem origin, without normalizing
away distinctions between flag levels. Source rows and stem are masked in
both template and image; all flag levels and both fonts compete.
"""
import functools,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_backbone_values import stem
from source_clock import head_ink
from octave_lines import staff_lines
@functools.lru_cache(maxsize=16)
def fonts(unit):return [(name,ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*unit)))for name in ['Bravura.otf','Leland.otf']]
def read(gray,head,staff,unit,up):
    if not head_ink(gray,{'head':head},unit)['accepted']:return None
    ss=stem(gray,head,unit,up)
    if ss is None:return None
    cx,fy,hy=ss['x'],ss['free_y'],ss['head_y'];xa,xb=round(cx-.2*unit),round(cx+2*unit);ya,yb=(round(fy-.3*unit),round(hy-.45*unit))if up else(round(hy+.45*unit),round(fy+.3*unit))
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]or yb<=ya:return None
    actual=(gray[ya:yb,xa:xb]<140).astype('uint8');mask=np.ones_like(actual)
    for col in range(actual.shape[1]):
        for y in staff_lines(staff,xa+col):mask[max(0,round(y-.12*unit)-ya):min(len(mask),round(y+.12*unit)+1-ya),col]=0
    mask[:,max(0,round(cx-.16*unit)-xa):round(cx+.16*unit)-xa+1]=0;observed=actual*mask;best={}
    for name,font in fonts(round(unit,1)):
        for level in [1,2,3,4]:
            ch=chr(0xe240+2*(level-1)+(0 if up else 1))
            for dx in range(-round(.15*unit),round(.15*unit)+1):
                for dy in range(-round(.22*unit),round(.22*unit)+1):
                    im=Image.new('L',(xb-xa,yb-ya),255);ImageDraw.Draw(im).text((cx-xa+dx,fy-ya+dy),ch,font=font,fill=0,anchor='ls');wanted=(np.asarray(im)<140).astype('uint8')*mask;intersection=np.sum((wanted>0)&(observed>0));iou=float(intersection/max(1,np.sum((wanted>0)|(observed>0))));r={'font':name,'level':level,'dx':dx,'dy':dy,'iou':iou}
                    if level not in best or iou>best[level]['iou']:best[level]=r
    rows=sorted(best.values(),key=lambda r:r['iou'],reverse=True);top=rows[0];margin=top['iou']-rows[1]['iou'];accepted=top['iou']>.55 and margin>.12
    return {**top,'accepted':accepted,'class_margin':margin,'scores':rows,'source_stem':ss,'source_box':[xa,ya,xb-xa,yb-ya],'physical_size_and_origin_preserved':True,'decoder_flag_level_not_used':True,'generic_fonts_only':True,'reference_used':False}
