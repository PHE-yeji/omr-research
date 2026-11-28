"""Prototype: classify actual clef ink against generic SMuFL glyphs.

The model supplies a search location only. Glyph type and staff line are
independently measured, including small mid-system clefs. No source-score
reference, token clef type or expected note sequence is used.
"""
import functools
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
CODES={'G':0xe050,'C':0xe05c,'F':0xe062}
@functools.lru_cache(maxsize=400)
def templates(unit):
    rows=[]
    for fname in ['Bravura.otf','Leland.otf']:
        for size in np.arange(.55,1.151,.025):
            font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/fname),round(4*unit*size))
            for sign,code in CODES.items():
                glyph=chr(code);box=font.getbbox(glyph,anchor='ls');w,h=box[2]-box[0],box[3]-box[1]
                canvas=Image.new('L',(w+8,h+8),255);draw=ImageDraw.Draw(canvas)
                draw.text((4-box[0],4-box[1]),glyph,font=font,anchor='ls',fill=0)
                ink=(np.asarray(canvas)<145).astype(np.uint8);ys,xs=np.where(ink)
                ink=ink[ys.min():ys.max()+1,xs.min():xs.max()+1]
                for aspect in [.85,.925,1,1.075,1.15]:
                    scaled=(cv2.resize(ink.astype(np.uint8)*255,(max(1,round(ink.shape[1]*aspect)),ink.shape[0]),interpolation=cv2.INTER_AREA)>100).astype(np.uint8)
                    rows.append({'sign':sign,'font':fname,'size':float(size),'aspect':aspect,'ink':scaled,'baseline_y':4-box[1]-int(ys.min())})
    return rows
def read(gray,point,lines):
    x,y=point;u=float(np.mean(np.diff(lines)))
    xa=max(0,round(x-2.3*u));xb=min(gray.shape[1],round(x+2.3*u))
    ya=max(0,round(lines[0]-3*u));yb=min(gray.shape[0],round(lines[-1]+3*u))
    # Measure line ink on a wider window than any clef glyph.
    wide_x=max(0,xa-round(4*u));wide_end=min(gray.shape[1],xb+round(4*u))
    wide=(gray[ya:yb,wide_x:wide_end]<150).astype(np.uint8)*255
    horizontal=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((1,max(3,round(3*u))),np.uint8))
    cleaned=cv2.subtract(wide,horizontal)
    cleaned=cv2.morphologyEx(cleaned,cv2.MORPH_CLOSE,np.ones((max(2,round(.22*u)),1),np.uint8))
    crop=cleaned[:,xa-wide_x:xb-wide_x];a=crop.astype(np.float32)/255
    rows=[]
    for t in templates(round(u,1)):
        ink=t['ink'];h,w=ink.shape
        if h>=a.shape[0] or w>=a.shape[1]:continue
        scores=cv2.matchTemplate(a,ink.astype(np.float32),cv2.TM_CCOEFF_NORMED)
        # A clef must anchor to an actual staff line, not to arbitrary ink.
        for line in range(1,6):
            expected_y=lines[5-line]-ya-t['baseline_y'];lo=max(0,round(expected_y-.28*u));hi=min(scores.shape[0],round(expected_y+.28*u)+1)
            if hi<=lo:continue
            _,score,_,location=cv2.minMaxLoc(scores[lo:hi]);xx,yy=location;yy+=lo
            if abs(xa+xx+w/2-x)>1.3*u:continue
            target=(a[yy:yy+h,xx:xx+w]>.5).astype(np.uint8)
            distance=cv2.distanceTransform(1-target,cv2.DIST_L2,3)
            coverage=float(np.mean(distance[ink>0]<=max(1,.09*u)))
            rows.append({'sign':t['sign'],'line':line,'score':float(score),'coverage':coverage,'font':t['font'],'size':t['size'],'aspect':t['aspect'],'box':[xa+xx,ya+yy,w,h],
                         'anchor_y':float(ya+yy+t['baseline_y']),'anchor_residual_units':float(abs(ya+yy+t['baseline_y']-lines[5-line])/u)})
    best={}
    for r in sorted(rows,key=lambda r:r['score'],reverse=True):best.setdefault((r['sign'],r['line']),r)
    ordered=sorted(best.values(),key=lambda r:r['score'],reverse=True)
    if not ordered:return {'accepted':False,'reason':'no_actual_clef_candidate'}
    top=ordered[0];margin=top['score']-ordered[1]['score'] if len(ordered)>1 else top['score']
    return {**top,'accepted':top['score']>.64 and top['coverage']>.86 and margin>.10,'margin':margin,'alternatives':ordered[:5],
            'basis':'actual_source_ink_generic_clef_templates_and_staff_line_anchor','model_type_used':False}

if __name__=='__main__':
    import json
    records=json.loads((ROOT/'round16/clef-probes/probes.json').read_text());images={};results=[]
    paths={'rhapsody':ROOT/'round5/rhapsody-test/baseline/page-05/source.png','op45':ROOT/'round14/op45-independent-test/baseline/page-04/source.png'}
    for r in records:
        name=r['case']
        if name not in images:images[name]=cv2.imread(str(paths[name]),0)
        v=read(images[name],r['token']['image_coordinates'],r['staff_lines']);results.append({'case':name,'token':r['token']['token_index'],'model':r['token']['rhythm'],'read':v})
        print(name,r['token']['token_index'],r['token']['rhythm'],v['sign'],v['line'],v['accepted'],round(v['score'],3),round(v['margin'],3),round(v['coverage'],3),flush=True)
    (ROOT/'round16/clef-probes/results.json').write_text(json.dumps(results,indent=2))
