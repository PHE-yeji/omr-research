"""Generic SMuFL rest matching on actual staff-cleaned source components.

Glyph names/codepoints: W3C SMuFL rests table (2019-03/SMuFL1.3).
Neither the decoder rest value nor reference score participates in matching.
"""
import functools
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from tuplet_digits import normalize
ROOT=Path(__file__).resolve().parents[1]
RESTS={0xe4e5:'quarter',0xe4e6:'eighth',0xe4e7:'16th',0xe4e8:'32nd',0xe4e9:'64th',0xe4ea:'128th'}
COMPETING={0xe260:'symbol:flat',0xe261:'symbol:natural',0xe262:'symbol:sharp',0xe263:'symbol:double-sharp',0xe264:'symbol:double-flat',0xe0a4:'symbol:filled-head',0xe240:'symbol:up-flag',0xe241:'symbol:down-flag'}
@functools.lru_cache(maxsize=8)
def templates(unit):
    result=[]
    for file in [ROOT/'accidental-cnn/fonts/Leland.otf',ROOT/'accidental-cnn/fonts/Bravura.otf']:
        font=ImageFont.truetype(str(file),round(4*unit))
        for code,kind in {**RESTS,**COMPETING}.items():
            canvas=Image.new('L',(220,260),255);d=ImageDraw.Draw(canvas);box=d.textbbox((0,0),chr(code),font=font);d.text((20-box[0],20-box[1]),chr(code),font=font,fill=0);ink=np.asarray(canvas)<140;yy,xx=np.where(ink)
            if not len(xx):continue
            result.append({'kind':kind,'font':file.name,'width':int(xx.max()-xx.min()+1),'height':int(yy.max()-yy.min()+1),'ink':normalize(ink.astype('uint8'))})
    return result
def read(gray,box,u):
    xa,ya,xb,yb=map(round,box)
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return []
    full=(gray[ya:yb,xa:xb]<140).astype('uint8')*255
    horizontal=cv2.morphologyEx(full,cv2.MORPH_OPEN,np.ones((1,round(3*u)),np.uint8));clean=cv2.subtract(full,horizontal)
    clean=cv2.morphologyEx(clean,cv2.MORPH_CLOSE,np.ones((max(2,round(.2*u)),1),np.uint8));_,labels,stats,_=cv2.connectedComponentsWithStats(clean);result=[]
    bank=templates(round(u,1))
    for i,(x,y,w,h,area)in enumerate(stats[1:],1):
        if not .35*u<w<2.2*u or not .7*u<h<5*u or area<.15*u*u:continue
        if x==0 or y==0 or x+w==clean.shape[1]or y+h==clean.shape[0]:continue
        a=normalize((labels==i).astype('uint8'));da=cv2.distanceTransform(1-a,cv2.DIST_L2,3);scores={}
        for t in bank:
            b=t['ink'];db=cv2.distanceTransform(1-b,cv2.DIST_L2,3);distance=float((db[a>0].mean()+da[b>0].mean())/2);iou=float(((a>0)&(b>0)).sum()/max(1,((a>0)|(b>0)).sum()));scale=max(abs(w/t['width']-1),abs(h/t['height']-1));score=distance+2*(1-iou)+scale
            row={'kind':t['kind'],'font':t['font'],'distance':distance,'iou':iou,'physical_scale_error':scale,'score':score}
            if t['kind']not in scores or score<scores[t['kind']]['score']:scores[t['kind']]=row
        ordered=sorted(scores.values(),key=lambda r:r['score']);best=ordered[0];margin=ordered[1]['score']-best['score'];accepted=bool(not best['kind'].startswith('symbol:')and best['distance']<1.5 and best['iou']>.3 and best['physical_scale_error']<.3 and margin>.35)
        result.append({'box':[int(x+xa),int(y+ya),int(w),int(h)],'kind':best['kind'],'accepted':accepted,'margin':margin,'scores':ordered,'generic_fonts_only':True,'source_pixels':True,'reference_used':False})
    return result
