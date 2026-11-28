"""Independent generic-font shape evidence for visible accidentals.

Separates staff ink before connected glyph extraction. It neither reads
decoder pitches nor counts expected notes; callers own glyph/head association.
"""
import functools,hashlib
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
CODES={'flat':0xe260,'natural':0xe261,'sharp':0xe262,'double_sharp':0xe263,'double_flat':0xe264}

def normalize(ink):
    yy,xx=np.where(ink>0)
    if not len(xx):return np.zeros((96,64),np.uint8)
    crop=ink[yy.min():yy.max()+1,xx.min():xx.max()+1]
    scale=min(56/crop.shape[1],88/crop.shape[0]);w=max(1,round(crop.shape[1]*scale));h=max(1,round(crop.shape[0]*scale))
    resized=(cv2.resize(crop.astype(np.uint8)*255,(w,h),interpolation=cv2.INTER_AREA)>100).astype(np.uint8)
    result=np.zeros((96,64),np.uint8);y=(96-h)//2;x=(64-w)//2;result[y:y+h,x:x+w]=resized
    return result

@functools.lru_cache(maxsize=1)
def templates():
    rows=[]
    for path in [ROOT/'accidental-cnn/fonts/Bravura.otf',ROOT/'accidental-cnn/fonts/Leland.otf',ROOT/'accidental-cnn/fonts/MScore.otf']:
        font=ImageFont.truetype(str(path),120)
        for label,code in CODES.items():
            canvas=Image.new('L',(180,240),255);d=ImageDraw.Draw(canvas);box=d.textbbox((0,0),chr(code),font=font)
            d.text((30-box[0],30-box[1]),chr(code),font=font,fill=0)
            ink=(np.asarray(canvas)<150).astype(np.uint8)
            baseline_box=font.getbbox(chr(code),anchor='ls')
            rows.append({'kind':label,'font':path.name,'ink':normalize(ink),
                         'pitch_baseline_fraction':-baseline_box[1]/(baseline_box[3]-baseline_box[1])})
    return rows

def classify(ink):
    a=normalize(ink);da=cv2.distanceTransform(1-a,cv2.DIST_L2,3);best={}
    for row in templates():
        b=row['ink'];db=cv2.distanceTransform(1-b,cv2.DIST_L2,3)
        distance=float((db[a>0].mean()+da[b>0].mean())/2)
        iou=float(np.sum((a>0)&(b>0))/max(1,np.sum((a>0)|(b>0))))
        score=distance+2*(1-iou)
        value={'kind':row['kind'],'font':row['font'],'distance':distance,'iou':iou,'score':score,
               'pitch_baseline_fraction':row['pitch_baseline_fraction']}
        if row['kind']not in best or score<best[row['kind']]['score']:best[row['kind']]=value
    ordered=sorted(best.values(),key=lambda x:x['score']);winner=ordered[0];margin=ordered[1]['score']-winner['score']
    return {'kind':winner['kind'],'distance':winner['distance'],'margin':margin,'scores':ordered,
            'pitch_baseline_fraction':winner['pitch_baseline_fraction'],'generic_fonts_only':True}

def candidates(gray,center,unit,left=None):
    hx,hy=center;xa=max(0,round(max(hx-4*unit,left if left is not None else 0)));xb=min(gray.shape[1],round(hx-.55*unit))
    ya=max(0,round(hy-2.5*unit));yb=min(gray.shape[0],round(hy+2.5*unit))
    if xb<=xa:return []
    ink=(gray[ya:yb,xa:xb]<150).astype(np.uint8)*255
    # Long line removal is computed outside the small accidental window,
    # otherwise a short glyph rail could be mistaken for a staff line.
    full=(gray[max(0,ya):yb,max(0,xa-round(4*unit)):min(gray.shape[1],xb+round(4*unit))]<150).astype(np.uint8)*255
    horizontal=cv2.morphologyEx(full,cv2.MORPH_OPEN,np.ones((1,max(3,round(3*unit))),np.uint8))
    start=xa-max(0,xa-round(4*unit));clean=cv2.subtract(ink,horizontal[:,start:start+xb-xa])
    clean=cv2.morphologyEx(clean,cv2.MORPH_CLOSE,np.ones((max(2,round(.25*unit)),1),np.uint8))
    _,labels,stats,centers=cv2.connectedComponentsWithStats(clean);out=[]
    for label,(box,cc)in enumerate(zip(stats[1:],centers[1:]),1):
        x,y,w,h,area=map(int,box);cx,cy=cc;cx+=xa;cy+=ya
        if not .3*unit<w<1.9*unit or not .65*unit<h<3.7*unit or area<.16*unit*unit:continue
        glyph=(labels[y:y+h,x:x+w]==label).astype(np.uint8)
        classification=classify(glyph)
        pitch_y=y+ya+h*classification['pitch_baseline_fraction']
        if abs(pitch_y-hy)>.45*unit:continue
        out.append({'box':[x+xa,y+ya,w,h],'center':[float(cx),float(cy)],
          'pitch_y':float(pitch_y),'pitch_residual_units':float(abs(pitch_y-hy)/unit),
          'source_glyph_sha256':hashlib.sha256(glyph.tobytes()).hexdigest(),'classification':classification,
          'head_gap_units':float((hx-(x+xa+w))/unit),'staff_line_removal':True})
    return out
