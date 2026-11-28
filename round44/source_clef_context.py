"""Read complete physical clefs against generic SMuFL glyphs and staff lines.

The decoder only proposes search locations. Sign, line and octave variants
compete from pixels; missing or contradictory clefs stop context propagation.
"""
import functools,json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from octave_lines import staff_lines
CODES={0xe050:('G',0),0xe051:('G',-2),0xe052:('G',-1),0xe053:('G',1),0xe054:('G',2),0xe05c:('C',0),0xe05d:('C',-1),0xe062:('F',0),0xe063:('F',-2),0xe064:('F',-1),0xe065:('F',1),0xe066:('F',2),0xe069:('unsupported',0),0xe06d:('unsupportedTAB',0)}
@functools.lru_cache(maxsize=32)
def templates(unit):
    rows=[]
    for name in ['Bravura.otf','Leland.otf']:
        for scale in [.65,.7,.75,.8,.85,.9,.95,1,1.05,1.1]:
            font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*unit*scale))
            for code,(sign,octave)in CODES.items():
                ch=chr(code);bbox=font.getbbox(ch,anchor='ls');im=Image.new('L',(220,300),255);ImageDraw.Draw(im).text((30-bbox[0],30-bbox[1]),ch,font=font,fill=0,anchor='ls');a=(np.asarray(im)<140).astype('float32');yy,xx=np.where(a)
                if not len(xx):continue
                ink=a[yy.min():yy.max()+1,xx.min():xx.max()+1];extra=np.zeros_like(ink)
                if octave and sign in ['G','F','C']:
                    basechr=chr({'G':0xe050,'F':0xe062,'C':0xe05c}[sign]);core=Image.new('L',(220,300),255);ImageDraw.Draw(core).text((30-bbox[0],30-bbox[1]),basechr,font=font,fill=0,anchor='ls');coreink=(np.asarray(core)<140).astype('float32')[yy.min():yy.max()+1,xx.min():xx.max()+1];extra=ink*(1-cv2.dilate(coreink,np.ones((3,3),np.uint8)))
                rows.append({'sign':sign,'octave_change':octave,'font':name,'scale':scale,'glyph':code,'top_from_origin':bbox[1]+int(yy.min())-30,'ink':ink,'mandatory_extra':extra})
    return rows
def read(gray,staff,point):
    x,y=point;ys=staff_lines(staff,x);unit=float(np.mean(np.diff(ys)));xa=max(0,round(x-3.8*unit));xb=min(gray.shape[1],round(x+3.8*unit));ya=max(0,round(ys[0]-4*unit));yb=min(gray.shape[0],round(ys[-1]+4*unit));ink=(gray[ya:yb,xa:xb]<140).astype('float32');valid=np.ones_like(ink)
    # Staff rows are independently supplied by five-line geometry. Mask
    # only the narrow true staff line pixels, in both source and template.
    for col in range(ink.shape[1]):
        for sy in staff_lines(staff,xa+col):
            lo,hi=max(0,round(sy-.12*unit)-ya),min(ink.shape[0],round(sy+.12*unit)+1-ya)
            if hi>lo:valid[lo:hi,col]=0
    actual=ink*valid;best={};connected=cv2.morphologyEx((actual>0).astype('uint8'),cv2.MORPH_CLOSE,np.ones((max(2,round(.18*unit)),1),np.uint8));_,component_labels,component_boxes,_=cv2.connectedComponentsWithStats(connected)
    for row in templates(round(unit,1)):
        t=row['ink'];h,w=t.shape
        if h>actual.shape[0]or w>actual.shape[1]:continue
        inter=cv2.matchTemplate(actual,t,cv2.TM_CCORR);expected=cv2.matchTemplate(valid,t,cv2.TM_CCORR);observed=cv2.matchTemplate(actual,np.ones_like(t),cv2.TM_CCORR)
        # All classes must explain the complete surrounding glyph. A tiny
        # percussion candidate cannot win by matching only the F-clef dots
        # while ignoring the adjacent connected bass-clef body.
        pxmargin,pymargin=round(.8*unit),round(.2*unit);padded=np.pad(actual,((pymargin,pymargin),(pxmargin,pxmargin)));surround=cv2.matchTemplate(padded,np.ones((h+2*pymargin,w+2*pxmargin),np.float32),cv2.TM_CCORR);unexplained=np.maximum(0,surround-observed);score=inter/np.maximum(1,expected+observed-inter+unexplained)
        if row['mandatory_extra'].sum()>0:
            extra=row['mandatory_extra'];support=cv2.matchTemplate(actual,extra,cv2.TM_CCORR)/np.maximum(1,cv2.matchTemplate(valid,extra,cv2.TM_CCORR));score[support<.55]=-1
        for line in range(1,6):
            origin=ys[5-line];top=origin+row['top_from_origin'];a,b=max(0,round(top-.25*unit)-ya),min(score.shape[0],round(top+.25*unit)-ya+1)
            if b<=a:continue
            cropped=score[a:b].copy();xx=np.arange(cropped.shape[1])+xa+w/2;cropped[:,np.abs(xx-x)>2*unit]=-1;_,fit,_,position=cv2.minMaxLoc(cropped);px,py=position;py+=a
            fragment=False
            for label,(cx,cy,cw,ch,area)in enumerate(component_boxes[1:],1):
                if area<.15*unit*unit:continue
                left,right,top,bottom=max(px,int(cx)),min(px+w,int(cx+cw)),max(py,int(cy)),min(py+h,int(cy+ch))
                if left>=right or top>=bottom:continue
                if np.count_nonzero(component_labels[top:bottom,left:right]==label)<.05*unit*unit:continue
                if cx<px-.3*unit or cy<py-.3*unit or cx+cw>px+w+.3*unit or cy+ch>py+h+.3*unit:fragment=True;break
            if fragment:continue
            r={k:v for k,v in row.items()if k not in ['ink','mandatory_extra']};r.update(line=line,iou=float(fit),box=[xa+px,ya+py,w,h],origin_y=origin,actual_top_error_spaces=abs(ya+py-(origin+row['top_from_origin']))/unit,octave_variant_requires_independent_extra_ink=True,complete_connected_glyph_component_required=True)
            key=(r['sign'],line,r['octave_change'])
            if key not in best or fit>best[key]['iou']:best[key]=r
    ranks=sorted(best.values(),key=lambda r:r['iou'],reverse=True)
    if len(ranks)<2:return {'accepted':False,'reason':'insufficient_competing_complete_clef_templates'}
    top=ranks[0];margin=top['iou']-ranks[1]['iou'];accepted=top['sign']in ['G','F','C']and top['iou']>.45 and margin>.12
    return {**top,'accepted':accepted,'margin':margin,'runners_up':ranks[1:4],'source_search_box':[xa,ya,xb-xa,yb-ya],'unit':unit,'classification_uses_decoder_sign':False,'generic_fonts_only':True,'reference_used':False}
def build(gray,segmentation,voices):
    bystaff={i:[]for i in range(len(segmentation['staffs']))};review=[]
    for pi,voice in enumerate(voices,1):
        if pi!=1:raise ValueError('Only a single piano part supported')
        for ti,token in enumerate(voice):
            if not token['rhythm'].startswith('clef'):continue
            point=token.get('image_coordinates')
            if not point:review.append({'token':ti,'reason':'clef_attention_missing'});continue
            x,y=point;staff_index=min(range(len(segmentation['staffs'])),key=lambda si:abs(np.mean(staff_lines(segmentation['staffs'][si],x))-y));staff=segmentation['staffs'][staff_index];r=read(gray,staff,point);r.update(token_index=ti,source_x=x,staff_index=staff_index);bystaff[staff_index].append(r)
    for si,rows in bystaff.items():
        staff=segmentation['staffs'][si];left=min(p['source_lines'][0][0]for p in staff['points']);u=float(np.mean(np.diff(staff_lines(staff,left))))
        if not any(r['source_x']<left+6*u for r in rows):
            point=[left+1.5*u,float(np.mean(staff_lines(staff,left)))];r=read(gray,staff,point);r.update(token_index=None,source_x=point[0],staff_index=si,source_search_basis='actual_local_staff_header_without_decoder_sign');rows.append(r)
        rows.sort(key=lambda r:r['source_x'])
        if not rows:review.append({'staff_index':si,'reason':'no_source_clef_proposal_on_staff'})
        elif any(not r['accepted']for r in rows):review.append({'staff_index':si,'reason':'unconfirmed_source_clef_stops_context'})
    return {'by_staff':bystaff,'review':review,'reference_used':False,'no_cross_system_inheritance_without_local_clef':True}
def at(context,staff_index,x):
    rows=context['by_staff'].get(staff_index,context['by_staff'].get(str(staff_index),[]));before=[r for r in rows if r['source_x']<x]
    if not before or not before[-1]['accepted']:return None
    r=before[-1]
    return (r['sign'],r['line'],r['octave_change']),r
if __name__=='__main__':
    case=ROOT/'round34/unseen-new-work/first-inference/baseline/page-04';gray=cv2.imread(str(case/'source.png'),0);r=build(gray,json.loads((case/'segmentation.json').read_text()),json.loads((case/'tokens.json').read_text()));(ROOT/'round37/clef-context.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
