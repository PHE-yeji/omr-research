"""Read isolated printed tuplet digits beside actual beam groups.

Templates are generic music/italic text fonts, never a crop from the score.
Association uses source stem side, beam span and symbol distance. Digit value
does not come from the number of attacks (that is checked separately).
"""
import hashlib
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]


def normalize(ink):
    if ink.max(initial=0)<=1:ink=ink*255
    ys,xs=np.where(ink>0)
    if not len(xs):return np.zeros((64,48),np.uint8)
    a=ink[ys.min():ys.max()+1,xs.min():xs.max()+1]
    # Preserve aspect ratio; separately retain geometry in result.
    scale=min(40/a.shape[1],56/a.shape[0]);w=max(1,round(a.shape[1]*scale));h=max(1,round(a.shape[0]*scale))
    a=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA);out=np.zeros((64,48),np.uint8)
    x=(48-w)//2;y=(64-h)//2;out[y:y+h,x:x+w]=a;return(out>80).astype(np.uint8)


def templates():
    rows=[]
    fonts=[(ROOT/'accidental-cnn/fonts/Bravura.otf',True),(ROOT/'accidental-cnn/fonts/Leland.otf',True),
           (Path(r'C:\Windows\Fonts\timesi.ttf'),False),(Path(r'C:\Windows\Fonts\timesbi.ttf'),False)]
    for path,smufl in fonts:
        if not path.exists():continue
        font=ImageFont.truetype(str(path),110)
        for value in range(2,10):
            canvas=Image.new('L',(180,220),255);d=ImageDraw.Draw(canvas)
            text=chr(0xe880+value)if smufl else str(value)
            box=d.textbbox((0,0),text,font=font);d.text((20-box[0],20-box[1]),text,font=font,fill=0)
            ink=(np.asarray(canvas)<130).astype(np.uint8);norm=normalize(ink)
            rows.append({'value':value,'font':path.name,'ink':norm})
        if not smufl:
            # Text is a real competing class: after a digit is erased, an
            # italic lyric/direction letter must not become the next-best7.
            for letter in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ':
                canvas=Image.new('L',(180,220),255);d=ImageDraw.Draw(canvas)
                box=d.textbbox((0,0),letter,font=font);d.text((20-box[0],20-box[1]),letter,font=font,fill=0)
                rows.append({'value':'text:'+letter,'font':path.name,'ink':normalize((np.asarray(canvas)<130).astype(np.uint8))})
    return rows


def read_digit(ink,bank):
    a=normalize(ink);rows=[]
    def counters(glyph):
        contours,hierarchy=cv2.findContours(glyph.astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
        if hierarchy is None:return 0
        return int(sum(bool(hierarchy[0][i][3]>=0 and cv2.contourArea(c)>8) for i,c in enumerate(contours)))
    holes=counters(a)
    for t in bank:
        b=t['ink'];da=cv2.distanceTransform((1-a).astype(np.uint8),cv2.DIST_L2,3);db=cv2.distanceTransform((1-b).astype(np.uint8),cv2.DIST_L2,3)
        distance=float((db[a>0].mean()+da[b>0].mean())/2)
        overlap=float(np.sum((a>0)&(b>0))/max(1,np.sum((a>0)|(b>0))))
        topology=abs(holes-counters(b))*.35
        rows.append({'value':t['value'],'font':t['font'],'distance':distance,'overlap':overlap,
                     'counter_mismatch_penalty':topology,'score':distance+1.5*(1-overlap)+topology})
    values={}
    for row in sorted(rows,key=lambda x:x['score']):values.setdefault(row['value'],row)
    ordered=sorted(values.values(),key=lambda x:x['score']);best=ordered[0];margin=ordered[1]['score']-best['score']
    accepted=isinstance(best['value'],int)and best['distance']<1.6 and margin>.25
    return {'value':best['value']if accepted else None,'proposed_value':best['value'],
            'template':best['font'],'distance':best['distance'],'margin':margin,
            'accepted':accepted,'scores':ordered,'template_source':'generic_fonts_only',
            'crop_sha256':hashlib.sha256(ink.tobytes()).hexdigest()}


def detached_candidates(gray,beam,unit,bank,direction):
    """Separate a digit joined to a staff line or sloping beam in the scan.

    Restrict pixels to the outer beam side, remove long horizontal staff ink,
    then close only tiny vertical line-removal gaps. The source window is
    retained so an accepted crop can be inspected and erased independently.
    """
    left=beam['x_start'];right=beam['x_end'];mid=(left+right)/2
    xa=max(0,round(left-.5*unit));xb=min(gray.shape[1],round(right+.5*unit))
    yy=[beam['slope']*x+beam['intercept']for x in[xa,xb]]
    ya=max(0,round(min(yy)-3.1*unit));yb=min(gray.shape[0],round(max(yy)+3.1*unit))
    ink=(gray[ya:yb,xa:xb]<130).astype(np.uint8)*255
    horizontal=cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((1,max(3,round(3*unit))),np.uint8))
    clean=cv2.subtract(ink,horizontal)
    rows,cols=np.indices(clean.shape);absolute_y=rows+ya;absolute_x=cols+xa
    offset=(absolute_y-(beam['slope']*absolute_x+beam['intercept']))*(1 if direction=='down'else-1)
    clean[(offset<.10*unit)|(offset>2.8*unit)]=0
    clean=cv2.morphologyEx(clean,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(max(2,round(.25*unit)),max(2,round(.25*unit)))))
    _,labels,stats,centres=cv2.connectedComponentsWithStats(clean);out=[]
    for label,(box,center)in enumerate(zip(stats[1:],centres[1:]),1):
        x,y,w,h,area=map(int,box);cx,cy=center;cx+=xa;cy+=ya
        if not .35*unit<w<1.4*unit or not .65*unit<h<1.9*unit:continue
        if abs(cx-mid)>.35*(right-left):continue
        component=(labels==label).astype(np.uint8)
        distance=cv2.distanceTransform(1-component,cv2.DIST_L2,3)
        merged=component.copy()
        for other_label,other in enumerate(stats[1:],1):
            if other_label==label:continue
            ox,oy,ow,oh,oa=map(int,other)
            if ow>.5*unit or oh>.5*unit or oa>.4*area or oa<3:continue
            if not x-.5*unit<ox<x+w or not y<oy<y+h:continue
            points=labels==other_label
            if points.any()and distance[points].min()<.4*unit:merged[points]=1
        yy0,xx0=np.where(merged>0);mx,my=int(xx0.min()),int(yy0.min());mw,mh=int(xx0.max()-mx+1),int(yy0.max()-my+1)
        glyph=merged[my:my+mh,mx:mx+mw]*255;digit=read_digit(glyph,bank)
        gap=(cy-(beam['slope']*cx+beam['intercept']))*(1 if direction=='down'else-1)
        out.append({'box':[mx+xa,my+ya,mw,mh],'center':[float(cx),float(cy)],
                    'beam_gap_units':float(gap/unit),'association_distance':float(abs(cx-mid)/unit+gap/(4*unit)),
                    'classification':digit,'detached_from_source_staff_or_beam':True,
                    'separation_policy':'long_horizontal_staff_removal_and_physical_outer_beam_side'})
    return out


def detect(image,beams):
    gray=cv2.imread(str(image),0)if not isinstance(image,np.ndarray)else image
    ink=(gray<130).astype(np.uint8)*255;_,labels,stats,centres=cv2.connectedComponentsWithStats(ink)
    unit=beams['unit'];bank=templates();result=[]
    for b in beams['beams']:
        if b['attack_count']<3:continue
        directions=[h['stem_direction']for a in b['attacks']for h in a['heads']]
        if not directions:continue
        direction=max(set(directions),key=directions.count)
        candidates=[];mid=(b['x_start']+b['x_end'])/2
        for label,(box,center)in enumerate(zip(stats[1:],centres[1:]),1):
            x,y,w,h,area=map(int,box);cx,cy=center
            if not .35*unit<w<1.4*unit or not .65*unit<h<1.9*unit:continue
            if not b['x_start']<=cx<=b['x_end']:continue
            beam_y=b['slope']*cx+b['intercept'];gap=(cy-beam_y)*(1 if direction=='down'else-1)
            if not .35*unit<gap<2.8*unit or abs(cx-mid)>.35*(b['x_end']-b['x_start']):continue
            word_neighbor=False
            for other in stats[1:]:
                ox,oy,ow,oh,_=map(int,other)
                if ox==x and oy==y:continue
                separation=max(ox-(x+w),x-(ox+ow))
                if 0<=separation<.35*unit and .5*unit<oh<2*unit and abs((oy+oh/2)-(y+h/2))<.4*unit:
                    word_neighbor=True;break
            if word_neighbor:continue
            glyph=(labels[y:y+h,x:x+w]==label).astype(np.uint8)*255
            digit=read_digit(glyph,bank)
            candidates.append({'box':[x,y,w,h],'center':[float(cx),float(cy)],'beam_gap_units':float(gap/unit),
                                'association_distance':abs(cx-mid)/unit+gap/(4*unit),'classification':digit})
        if not any(c['classification']['accepted']for c in candidates):
            candidates.extend(detached_candidates(gray,b,unit,bank,direction))
        if not candidates:continue
        best=min(candidates,key=lambda x:x['association_distance'])
        result.append({'beam_id':b['id'],'attack_count':b['attack_count'],'stem_direction':direction,**best,
                       'reference_used':False,'attack_count_used_to_classify_digit':False})
    return result
