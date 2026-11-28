"""Prototype for multi-digit printed tuplet counts, independent of note count."""
import functools,json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from tuplet_digits import templates,read_digit,normalize
@functools.lru_cache(maxsize=1)
def bank():
    result=templates()
    for path,smufl in [(ROOT/'accidental-cnn/fonts/Bravura.otf',True),(ROOT/'accidental-cnn/fonts/Leland.otf',True),(Path(r'C:\Windows\Fonts\timesi.ttf'),False),(Path(r'C:\Windows\Fonts\timesbi.ttf'),False)]:
        if not path.exists():continue
        font=ImageFont.truetype(str(path),110)
        for value in [0,1]:
            text=chr(0xe880+value)if smufl else str(value);im=Image.new('L',(180,220),255);d=ImageDraw.Draw(im);b=d.textbbox((0,0),text,font=font)
            d.text((20-b[0],20-b[1]),text,font=font,fill=0);result.append({'value':value,'font':path.name,'ink':normalize((np.asarray(im)<130).astype(np.uint8))})
    return result
def detect(image,beams):
    gray=cv2.imread(str(image),0)if not isinstance(image,np.ndarray)else image
    ink=(gray<130).astype(np.uint8)*255;_,labels,stats,centers=cv2.connectedComponentsWithStats(ink);u=beams['unit'];result=[];cache={}
    for b in beams['beams']:
        if b['attack_count']<3:continue
        directions=[h['stem_direction']for a in b['attacks']for h in a['heads']]
        if not directions:continue
        direction=max(set(directions),key=directions.count);side=1 if direction=='down'else -1;mid=(b['x_start']+b['x_end'])/2;symbols=[]
        for label,box in enumerate(stats[1:],1):
            x,y,w,h,area=map(int,box);cx,cy=centers[label];gap=(cy-b['slope']*cx-b['intercept'])*side
            if not .25*u<w<1.5*u or not .65*u<h<1.9*u or not .35*u<gap<2.8*u:continue
            if not b['x_start']<=cx<=b['x_end']or abs(cx-mid)>.35*(b['x_end']-b['x_start']):continue
            symbols.append({'label':label,'box':[x,y,w,h],'center':[float(cx),float(cy)],'gap':float(gap/u)})
        symbols.sort(key=lambda v:v['box'][0]);groups=[]
        for v in symbols:
            if groups:
                old=groups[-1][-1];x,y,w,h=old['box'];xx,yy,ww,hh=v['box'];separation=xx-x-w
                if -.05*u<=separation<.55*u and abs((y+h)-(yy+hh))<.25*u and .7<h/hh<1.4:groups[-1].append(v);continue
            groups.append([v])
        for group in groups:
            if not 2<=len(group)<=3:continue
            classified=[]
            for v in group:
                label=v['label'];x,y,w,h=v['box']
                if label not in cache:cache[label]=read_digit((labels[y:y+h,x:x+w]==label).astype(np.uint8)*255,bank())
                classified.append({**v,'classification':cache[label]})
            if not all(v['classification']['accepted']for v in classified)or classified[0]['classification']['value']==0:continue
            value=int(''.join(str(v['classification']['value'])for v in classified));x=min(v['box'][0]for v in group);y=min(v['box'][1]for v in group);right=max(v['box'][0]+v['box'][2]for v in group);bottom=max(v['box'][1]+v['box'][3]for v in group)
            result.append({'beam_id':b['id'],'box':[x,y,right-x,bottom-y],'center':[(x+right)/2,(y+bottom)/2],
                'classification':{'value':value,'accepted':True,'components':classified,'template_source':'generic_fonts_only'},'stem_direction':direction,
                'association_distance':abs((x+right)/2-mid)/u+sum(v['gap']for v in group)/(4*len(group)),
                'reference_used':False,'attack_count_used_to_classify_digit':False,'basis':'adjacent_independently_read_digits_on_actual_outer_beam_side'})
    return result
if __name__=='__main__':
    r=ROOT/'round16/op27-full-entry-final';beams=json.loads((r/'page-05/beam-graph.json').read_text());rr=detect(r/'baseline/page-05/source.png',beams)
    (ROOT/'round17/op27-multidigit-probe.json').write_text(json.dumps(rr,indent=2));print(json.dumps([{'beam':v['beam_id'],'value':v['classification']['value'],'box':v['box']}for v in rr],indent=2))
