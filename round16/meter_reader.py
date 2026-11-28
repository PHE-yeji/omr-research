"""Prototype: actual vertically stacked time-signature digits on staff lines.

Search every staff, without trusting model time-signature labels. This first
version accepts single-digit numerators and 2/4/8 denominators; compound,
additive and common/cut-time glyphs are not yet supported.
"""
import functools,hashlib,json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from accidental_shapes import normalize
from octave_lines import staff_lines
@functools.lru_cache(maxsize=1)
def templates():
    rows=[]
    for fname in ['Bravura.otf','Leland.otf']:
        font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/fname),120)
        for value in range(10):
            c=chr(0xe080+value);box=font.getbbox(c)
            im=Image.new('L',(160,180),255);ImageDraw.Draw(im).text((20-box[0],20-box[1]),c,font=font,fill=0)
            ink=normalize((np.asarray(im)<145).astype(np.uint8))
            rows.append({'value':value,'font':fname,'ink':ink,'dt':cv2.distanceTransform(1-ink,cv2.DIST_L2,3)})
    return rows
def classify(ink):
    a=normalize(ink);dt=cv2.distanceTransform(1-a,cv2.DIST_L2,3);best={}
    for t in templates():
        b=t['ink'];distance=float((t['dt'][a>0].mean()+dt[b>0].mean())/2)
        iou=float(np.sum((a>0)&(b>0))/max(1,np.sum((a>0)|(b>0))))
        r={'value':t['value'],'font':t['font'],'distance':distance,'iou':iou,'score':distance+2*(1-iou)}
        if t['value'] not in best or r['score']<best[t['value']]['score']:best[t['value']]=r
    rr=sorted(best.values(),key=lambda r:r['score']);top=rr[0];margin=rr[1]['score']-top['score']
    return {**top,'margin':margin,'accepted':top['distance']<1.1 and top['iou']>.55 and margin>.25,'alternatives':rr[:3]}
def detect(gray,segmentation):
    results=[];rejected=[]
    for si,staff in enumerate(segmentation['staffs']):
        left=round(min(p['source_lines'][0][0] for p in staff['points']));right=round(max(p['source_lines'][0][0] for p in staff['points']))
        u=float(np.mean(np.diff(staff_lines(staff,(left+right)/2))))
        top=min(staff_lines(staff,left)[0],staff_lines(staff,right)[0]);bottom=max(staff_lines(staff,left)[-1],staff_lines(staff,right)[-1])
        xa=max(0,left-round(u));xb=min(gray.shape[1],right+round(u));ya=max(0,round(top-.7*u));yb=min(gray.shape[0],round(bottom+.7*u))
        ink=(gray[ya:yb,xa:xb]<145).astype(np.uint8)*255
        horizontal=cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((1,max(3,round(3*u))),np.uint8))
        clean=cv2.subtract(ink,horizontal);clean=cv2.morphologyEx(clean,cv2.MORPH_CLOSE,np.ones((max(2,round(.18*u)),1),np.uint8))
        # Stacked digits often touch at the middle staff line. Their known
        # upper/lower cells must be separated before component extraction.
        for xx in range(clean.shape[1]):
            mid=round(staff_lines(staff,xa+xx)[2]-ya)
            clean[max(0,mid-1):min(clean.shape[0],mid+1),xx]=0
        _,labels,stats,_=cv2.connectedComponentsWithStats(clean);digits=[]
        for label,(x,y,w,h,area) in enumerate(stats[1:],1):
            x,y,w,h,area=map(int,(x,y,w,h,area));cx=xa+x+w/2;cy=ya+y+h/2;ys=staff_lines(staff,cx)
            if not .45*u<w<2.1*u or not 1.5*u<h<2.4*u or area<.45*u*u:continue
            half=min([0,1],key=lambda half:abs(cy-ys[1+2*half]))
            if abs(cy-ys[1+2*half])>.32*u:continue
            glyph=(labels[y:y+h,x:x+w]==label).astype(np.uint8);v=classify(glyph)
            digits.append({'half':half,'center':[cx,cy],'box':[xa+x,ya+y,w,h],'glyph_sha256':hashlib.sha256(glyph.tobytes()).hexdigest(),'classification':v})
        for upper in [d for d in digits if d['half']==0]:
            lower=[d for d in digits if d['half']==1 and abs(d['center'][0]-upper['center'][0])<.3*u]
            if len(lower)!=1:continue
            lower=lower[0];n,d=upper['classification'],lower['classification']
            row={'staff_index':si,'x':(upper['center'][0]+lower['center'][0])/2,'unit':u,'numerator':n['value'],'denominator':d['value'],'upper':upper,'lower':lower,
                 'accepted':n['accepted'] and d['accepted'] and n['value']>0 and d['value'] in [2,4,8],
                 'basis':'actual_stacked_digits_shape_and_five_line_geometry','model_meter_used':False}
            (results if row['accepted'] else rejected).append(row)
    return {'accepted':results,'review':rejected,'supported':'single-digit stacked numeric meter only','absence_certifies_no_change':False}
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--case',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    gray=cv2.imread(str(args.case/'source.png'),0);s=json.loads((args.case/'segmentation.json').read_text());r=detect(gray,s)
    args.out.write_text(json.dumps(r,indent=2));print(json.dumps({'accepted':[(v['staff_index'],v['numerator'],v['denominator'])for v in r['accepted']],'review':len(r['review'])}))
