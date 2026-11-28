"""Competing printed fingering shape evidence for an accidental proposal."""
import functools,json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'rhythm'))
from accidental_shapes import normalize,candidates
@functools.lru_cache(maxsize=64)
def bank(target_height):
    rows=[]
    paths=[Path(r'C:\Windows\Fonts')/fname for fname in ['times.ttf','timesbd.ttf','timesi.ttf','timesbi.ttf','georgiab.ttf','cambriab.ttf','palab.ttf']]+[ROOT/'accidental-cnn/fonts'/n for n in ['Bravura.otf','Leland.otf']]
    for path in paths:
        fname=path.name;smufl=path.suffix=='.otf';font=ImageFont.truetype(str(path),120)
        for value in '12345':
            glyph=chr(0xed10+int(value))if smufl else value
            box=font.getbbox(glyph);height=box[3]-box[1]
            for delta in [-1,0,1]:
                f=ImageFont.truetype(str(path),max(6,round(120*(target_height+delta)/height)))
                im=Image.new('L',(180,200),255);d=ImageDraw.Draw(im);box=d.textbbox((0,0),glyph,font=f);d.text((20-box[0],20-box[1]),glyph,font=f,fill=0)
                b=normalize((np.asarray(im)<145).astype(np.uint8));rows.append((value,fname,b,cv2.distanceTransform(1-b,cv2.DIST_L2,3)))
    return rows
def read(gray,center,unit,left):
    rows=[]
    for c in candidates(gray,center,unit,left):
        x,y,w,h=c['box'];a=normalize((gray[y:y+h,x:x+w]<150).astype(np.uint8));da=cv2.distanceTransform(1-a,cv2.DIST_L2,3);scores=[]
        for value,font,b,db in bank(h):
            distance=float((db[a>0].mean()+da[b>0].mean())/2);iou=float(np.sum((a>0)&(b>0))/max(1,np.sum((a>0)|(b>0))))
            scores.append({'digit':value,'font':font,'distance':distance,'iou':iou,'score':distance+2*(1-iou)})
        best=min(scores,key=lambda r:r['score']);rows.append({'glyph':c,'fingering':best,'accepted':best['distance']<.7 and best['iou']>.65 and c['classification']['scores'][0]['score']-best['score']>.8})
    return rows
def reject_proposal(gray,head,heads,unit,left,proposed):
    clipped=[c for c in candidates(gray,head['center'],unit,left)if c['classification']['kind']==proposed]
    if not clipped:return None
    # Re-read complete components on the wider image; a crop boundary must
    # not cut the left stroke of a digit into an accidental-like fragment.
    complete=read(gray,head['center'],unit,None);evidence=[]
    for c in clipped:
        x,y,w,h=c['box'];matches=[]
        for r in complete:
            if not r['accepted']:continue
            xx,yy,ww,hh=r['glyph']['box'];overlap=max(0,min(x+w,xx+ww)-max(x,xx))*max(0,min(y+h,yy+hh)-max(y,yy))
            if overlap<.8*w*h:continue
            # The actual digit sits over another source note's column,
            # rather than being a sign placed to this head's left.
            owners=[i for i,other in enumerate(heads)if i!=head['head_id']and abs(other['center'][0]-(xx+ww/2))<.6*unit and .65*unit<other['center'][1]-(yy+hh/2)<3.5*unit]
            if owners:matches.append({**r,'fingering_source_head_ids':owners})
        if len(matches)!=1:return None
        evidence.extend(matches)
    return {'reason':'actual_fingering_digit_belongs_above_another_source_head','evidence':evidence,'reference_used':False}
