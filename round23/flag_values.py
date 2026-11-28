"""Read an attached flag using actual stem endpoints and generic SMuFL fonts."""
import functools
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from source_backbone_values import stem
from source_clock import head_ink
from accidental_shapes import normalize
ROOT=Path(__file__).resolve().parents[1]

@functools.lru_cache(maxsize=8)
def templates(unit):
    rows=[]
    for file in [ROOT/'accidental-cnn/fonts/Leland.otf',ROOT/'accidental-cnn/fonts/Bravura.otf']:
        font_size=round(4*unit);font=ImageFont.truetype(str(file),font_size)
        for level in range(1,4):
            for up in[True,False]:
                code=0xe240+2*(level-1)+(0 if up else 1);canvas=Image.new('L',(200,240),255);draw=ImageDraw.Draw(canvas);box=draw.textbbox((0,0),chr(code),font=font);draw.text((20-box[0],20-box[1]),chr(code),font=font,fill=0);ink=np.asarray(canvas)<150;yy,xx=np.where(ink);a=ink[yy.min():yy.max()+1,xx.min():xx.max()+1].copy()
                # The source stem is removed from the observed crop too.
                edge=max(1,round(.15*unit));a[:,:edge]=False if up else a[:,:edge]
                if not up:a[:,-edge:]=False
                rows.append({'level':level,'up':up,'font':file.name,'ink':normalize(a.astype(np.uint8))})
    return rows

def read(gray,head,staff,u,up):
    if not head_ink(gray,{'head':head},u)['accepted']:return None
    ss=stem(gray,head,u,up)
    if ss is None:return None
    x,fy=ss['x'],ss['free_y'];hy=head['center'][1]
    if up:xa,xb=round(x+.15*u),round(x+1.8*u);ya,yb=round(fy-.15*u),round(min(fy+3.3*u,hy-.5*u))
    else:xa,xb=round(x-1.8*u),round(x-.15*u);ya,yb=round(max(fy-3.3*u,hy+.5*u)),round(fy+.15*u)
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]or ya>=yb:return None
    lx=max(0,xa-round(4*u));rx=min(gray.shape[1],xb+round(4*u));full=(gray[ya:yb,lx:rx]<140).astype(np.uint8)*255;horizontal=cv2.morphologyEx(full,cv2.MORPH_OPEN,np.ones((1,round(3*u)),np.uint8));clean=cv2.subtract(full,horizontal)[:,xa-lx:xb-lx]
    clean=cv2.morphologyEx(clean,cv2.MORPH_CLOSE,np.ones((max(2,round(.2*u)),1),np.uint8))
    _,labels,stats,_=cv2.connectedComponentsWithStats(clean);regions=[]
    for i,(xx,yy,w,h,area)in enumerate(stats[1:],1):
        if .35*u<w<1.8*u and 1.2*u<h<3.4*u and area>.2*u*u:
            # The flag must attach to the physical stem's free-end region.
            distance=(xx+xa-x)if up else(x-(xx+xa+w))
            endgap=(yy+ya-fy)if up else(fy-(yy+ya+h))
            if distance<.45*u and abs(endgap)<.4*u:regions.append((i,[xx+xa,yy+ya,w,h]))
    if len(regions)!=1:return None
    i,box=regions[0];box=list(map(int,box));a=normalize((labels==i).astype(np.uint8));da=cv2.distanceTransform(1-a,cv2.DIST_L2,3);scores={}
    for row in templates(round(u,1)):
        if row['up']!=up:continue
        b=row['ink'];db=cv2.distanceTransform(1-b,cv2.DIST_L2,3);distance=float((db[a>0].mean()+da[b>0].mean())/2);iou=float(np.sum((a>0)&(b>0))/max(1,np.sum((a>0)|(b>0))));score=distance+2*(1-iou);r={'level':row['level'],'font':row['font'],'distance':distance,'iou':iou,'score':score}
        if r['level']not in scores or score<scores[r['level']]['score']:scores[r['level']]=r
    rows=sorted(scores.values(),key=lambda r:r['score']);best=rows[0];margin=rows[1]['score']-best['score']
    return {'accepted':best['distance']<1.5 and best['iou']>.25 and margin>.6,'level':best['level'],'margin':margin,'scores':rows,'actual_flag_box':box,'source_stem':ss,'generic_fonts_only':True,'reference_used':False}
