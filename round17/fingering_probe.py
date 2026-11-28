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
if __name__=='__main__':
    g=json.loads((ROOT/'round17/op27-page05-v2/page-05/source-events.json').read_text());h=next(h for a in g['attacks']for h in a['heads']if h['head_id']==266)
    r=read(cv2.imread(g['source'],0),h['center'],19.1,h['visible_glyph_classifier']['previous_head_left_boundary']);(ROOT/'round17/fingering-probe.json').write_text(json.dumps(r,indent=2));print(json.dumps([{'finger':r['fingering'],'accepted':r['accepted']}for r in r],indent=2))
