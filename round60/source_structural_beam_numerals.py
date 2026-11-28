"""Compete independent beam-side numerals with positively owned source glyphs.

Complete actual beam ridges are owned pixels; already proved notehead centres
cannot seed another independent printed numeral. An isolated source1 is only
owned after whole-component competition against all digits1–9. No digit2–9 is
explained as a fingering here, and no tuplet ratio is ever inferred.
"""
import functools
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from source_beam_digit_exclusion import templates as old_templates
from accidental_shapes import normalize
from accidental_shapes import candidates as signs
ROOT=Path(__file__).resolve().parents[1]
@functools.lru_cache(maxsize=16)
def templates(unit):
    bank=[]
    fonts=[(ROOT/'accidental-cnn/fonts'/f,True)for f in ['Bravura.otf','Leland.otf','MScore.otf']]
    fonts += [(Path('C:/Windows/Fonts')/f,False)for f in ['timesi.ttf','timesbi.ttf']]
    for path,smufl in fonts:
        if not path.exists():continue
        for size in range(round(.65*unit),round(4.5*unit)+1):
            font=ImageFont.truetype(str(path),size)
            for digit in range(2,10):
                ch=chr(0xe880+digit)if smufl else str(digit)
                box=font.getbbox(ch);w,h=box[2]-box[0],box[3]-box[1]
                if not .35*unit<w<1.4*unit or not .65*unit<h<1.9*unit:continue
                im=Image.new('L',(w+4,h+4),255);ImageDraw.Draw(im).text((2-box[0],2-box[1]),ch,font=font,fill=0)
                ink=np.asarray(im)<130;yy,xx=np.where(ink)
                if not len(xx):continue
                ink=ink[yy.min():yy.max()+1,xx.min():xx.max()+1].astype(np.float32)
                # Font advance boxes can be larger than the actual ink.
                # Apply the declared physical glyph range to the rendered
                # pixels, rather than silently admitting tiny partial strokes.
                ih,iw=ink.shape
                if not .35*unit<iw<1.4*unit or not .65*unit<ih<1.9*unit:continue
                bank.append({'value':digit,'font':path.name,'size':size,'ink':ink})
    return bank

@functools.lru_cache(maxsize=24)
def one_bank(height):
    rows=[]
    for name in ['times.ttf','timesbd.ttf','timesi.ttf','timesbi.ttf','georgiab.ttf']:
      path=Path('C:/Windows/Fonts')/name
      for value in range(1,10):
        base=ImageFont.truetype(str(path),120);box=base.getbbox(str(value));hh=box[3]-box[1]
        for d in [-1,0,1]:
            f=ImageFont.truetype(str(path),max(6,round(120*(height+d)/hh)));box=f.getbbox(str(value));im=Image.new('L',(180,200),255);ImageDraw.Draw(im).text((20-box[0],20-box[1]),str(value),font=f,fill=0);a=normalize((np.asarray(im)<145).astype(np.uint8));rows.append({'value':value,'font':name,'ink':a,'distance':cv2.distanceTransform(1-a,cv2.DIST_L2,3)})
    return rows
def isolated_ones(gray,u,box):
    xa,ya,xb,yb=box;ink=(gray[ya:yb,xa:xb]<130).astype(np.uint8);_,labels,stats,_=cv2.connectedComponentsWithStats(ink);out=[]
    for li,(x,y,w,h,area)in enumerate(stats[1:],1):
        if x==0 or y==0 or x+w==ink.shape[1]or y+h==ink.shape[0]or not .2*u<w<1.2*u or not .6*u<h<1.9*u:continue
        glyph=normalize((labels[y:y+h,x:x+w]==li).astype(np.uint8));distance=cv2.distanceTransform(1-glyph,cv2.DIST_L2,3);ranks={}
        for t in one_bank(int(h)):
            a=t['ink'];d=float((t['distance'][glyph>0].mean()+distance[a>0].mean())/2);iou=float(np.sum((glyph>0)&(a>0))/max(1,np.sum((glyph>0)|(a>0))));r={'value':t['value'],'font':t['font'],'distance':d,'iou':iou,'score':d+2*(1-iou)}
            if t['value']not in ranks or r['score']<ranks[t['value']]['score']:ranks[t['value']]=r
        rr=sorted(ranks.values(),key=lambda r:r['score']);best=rr[0];margin=rr[1]['score']-best['score']
        if best['value']==1 and best['distance']<.8 and best['iou']>.65 and margin>.25:out.append({'box':[int(x+xa),int(y+ya),int(w),int(h)],'classification':best,'margin':margin,'whole_component_competed_all_digits_1_through_9':True})
    return out

def actual_signs(gray,heads,u):
    out=[]
    for r in heads:
        hx,hy=r['head']['center'];xa=max(0,round(hx-4*u));xb=min(gray.shape[1],round(hx-.55*u));ya=max(0,round(hy-2.5*u));yb=min(gray.shape[0],round(hy+2.5*u))
        if xb<=xa:continue
        ink=(gray[ya:yb,xa:xb]<150).astype(np.uint8)*255;left=max(0,xa-round(4*u));right=min(gray.shape[1],xb+round(4*u));wide=(gray[ya:yb,left:right]<150).astype(np.uint8)*255;horizontal=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((1,max(3,round(3*u))),np.uint8));clean=cv2.subtract(ink,horizontal[:,xa-left:xb-left]);clean=cv2.morphologyEx(clean,cv2.MORPH_CLOSE,np.ones((max(2,round(.25*u)),1),np.uint8));_,labels,stats,_=cv2.connectedComponentsWithStats(clean)
        for p in signs(gray,r['head']['center'],u):
            c=p['classification']
            if not(c['distance']<.5 and c['margin']>.5 and .2<p['head_gap_units']<2.5):continue
            x,y,w,h=p['box'];components=[i for i,bb in enumerate(stats[1:],1)if list(map(int,bb[:4]))==[x-xa,y-ya,w,h]]
            if len(components)!=1:continue
            glyph=normalize((labels[y-ya:y-ya+h,x-xa:x-xa+w]==components[0]).astype(np.uint8));da=cv2.distanceTransform(1-glyph,cv2.DIST_L2,3);scores=[]
            for t in one_bank(h):
                a=t['ink'];d=float((t['distance'][glyph>0].mean()+da[a>0].mean())/2);iou=float(np.sum((glyph>0)&(a>0))/max(1,np.sum((glyph>0)|(a>0))));scores.append({'value':t['value'],'font':t['font'],'distance':d,'iou':iou,'score':d+2*(1-iou)})
            best=min(scores,key=lambda d:d['score']);margin=best['score']-c['scores'][0]['score']
            if margin>.6 and not any(q['box']==p['box']for q in out):out.append({**p,'complete_same_glyph_digit_competitor':best,'accidental_over_any_digit_margin':margin})
    return out

def complete_curves(gray,u,box,heads):
    xa,ya,xb,yb=box;xa=max(0,xa-round(12*u));xb=min(gray.shape[1],xb+round(12*u));ya=max(0,ya-round(2*u));yb=min(gray.shape[0],yb+round(2*u));ink=(gray[ya:yb,xa:xb]<130).astype(np.uint8);owned_stems=[]
    for r in heads:
        s=r['value']['stem']
        if s is None:continue
        low,high=sorted([s['head_y'],s['free_y']]);lo=max(0,round(s['x']-.13*u)-xa);hi=min(ink.shape[1],round(s['x']+.13*u)+1-xa);aa=max(0,round(low)-ya);bb=min(len(ink),round(high)+1-ya)
        if hi>lo and bb>aa:ink[aa:bb,lo:hi]=0;owned_stems.append(s)
    _,labels,stats,_=cv2.connectedComponentsWithStats(ink);out=[]
    for li,(x,y,w,h,area)in enumerate(stats[1:],1):
        if x==0 or y==0 or x+w==ink.shape[1]or y+h==ink.shape[0]or not 1.5*u<w<32*u or not .2*u<h<4*u:continue
        yy,xx=np.where(labels==li);profile=[]
        for px in range(x,x+w):
            ys=np.sort(yy[xx==px])
            if not len(ys)or np.max(np.diff(ys),initial=0)>1.1:break
            profile.append([px+xa,float(np.median(ys)+ya),len(ys)])
        if len(profile)!=w:continue
        a=np.asarray(profile);t=(a[:,0]-a[0,0])/(w-1);poly=np.polyfit(t,a[:,1],2)
        if abs(poly[0])<1e-8:continue
        error=float(np.sqrt(np.mean((a[:,1]-np.polyval(poly,t))**2)));vertex=float(-poly[1]/(2*poly[0]));sag=float(abs(poly[0])/4);middle=float(np.median(a[(t>.25)&(t<.75),2]));ends=[int(a[0,2]),int(a[-1,2])]
        if not(.25<vertex<.75 and .2*u<sag<3*u and error<.1*u and np.percentile(a[:,2],95)<.45*u and max(ends)<=min(.2*u,.5*middle)):continue
        out.append({'box':[int(x+xa),int(y+ya),int(w),int(h)],'full_actual_component_contiguous_thin_quadratic':True,'both_actual_ends_taper':True,'rms':error,'vertex':vertex,'bulge_spaces':sag/u,'endpoint_thickness':ends,'source_component_not_cut_at_window_boundary':True,'only_independently_measured_stem_columns_excluded':owned_stems})
    return out

def read(gray,beam,u,heads,owned_signs=None,barlines=None):
    directions={h['stem_direction']for a in beam['attacks']for h in a['heads']}
    if len(directions)!=1:raise ValueError('unique_numeric_side_required')
    side=1 if next(iter(directions))=='down'else-1;left,right=beam['x_start'],beam['x_end'];mid=(left+right)/2
    xa=max(0,round(left-u));xb=min(gray.shape[1],round(right+u));yy=[beam['slope']*x+beam['intercept']for x in [xa,xb]];ya=max(0,round(min(yy)-5*u));yb=min(gray.shape[0],round(max(yy)+5*u));ink=(gray[ya:yb,xa:xb]<130).astype(np.float32);valid=np.ones_like(ink)
    for px in range(ink.shape[1]):
        x=xa+px
        if not left<=x<=right:continue
        y=beam['slope']*x+beam['intercept'];thick=beam['thickness']/2+.02*u;lo=max(0,round(y-thick)-ya);hi=min(len(valid),round(y+thick)+1-ya)
        if hi>lo:valid[lo:hi,px]=0
    for r in heads:
        s=r['value']['stem']
        if s is None:continue
        low,high=sorted([s['head_y'],s['free_y']]);lo=max(0,round(s['x']-.13*u)-xa);hi=min(valid.shape[1],round(s['x']+.13*u)+1-xa);aa=max(0,round(low)-ya);bb=min(len(valid),round(high)+1-ya)
        if hi>lo and bb>aa:valid[aa:bb,lo:hi]=0
    ones=isolated_ones(gray,u,[xa,ya,xb,yb]);curves=complete_curves(gray,u,[xa,ya,xb,yb],heads)
    if barlines:
        from source_barline_crossing_curves import read as crossing_curves
        curves+=crossing_curves(gray,u,[xa,ya,xb,yb],barlines)
    ranks={};tested=0;owned=[{'kind':'positive_notehead','center':r['shape_proof']['center'],'size':r['shape_proof']['size']}for r in heads]
    for p in curves:
        x,y,w,h=p['box'];owned.append({'kind':'complete_actual_thin_tapered_curve','center':[x+w/2,y+h/2],'size':[w,h]})
    for o in ones:
        x,y,w,h=o['box'];owned.append({'kind':'whole_component_digit1','center':[x+w/2,y+h/2],'size':[w,h]})
    owned_signs=actual_signs(gray,heads,u)if owned_signs is None else owned_signs
    for p in owned_signs:
        x,y,w,h=p['box'];owned.append({'kind':'positive_complete_accidental','center':[x+w/2,y+h/2],'size':[w,h]})
    for row in templates(round(u,1)):
        t=row['ink'];h,w=t.shape
        if h>ink.shape[0]or w>ink.shape[1]:continue
        mass=cv2.matchTemplate(valid,t,cv2.TM_CCORR);matched=cv2.matchTemplate(ink*valid,t,cv2.TM_CCORR);support=matched/np.maximum(1,mass)
        y,x=np.indices(support.shape);cx=x+xa+(w-1)/2;cy=y+ya+(h-1)/2;gap=side*(cy-(beam['slope']*cx+beam['intercept']))/u;allowed=(abs(cx-mid)<=.35*(right-left))&(cx>=left)&(cx<=right)&(gap>.35)&(gap<2.8)
        # An independent printed numeral must lie outside the measured beam
        # body. A tiny glyph hidden inside already owned beam ink is neither
        # positive numeral evidence nor white-space absence evidence.
        edge=beam['slope']*cx+beam['intercept']+side*(beam['thickness']/2+.15*u)
        allowed &= ((y+ya)>edge)if side==1 else((y+ya+h-1)<edge)
        for o in owned:
            ox,oy=o['center'];ow,oh=o['size'];allowed &= ~((abs(cx-ox)<=ow/2+.1*u)&(abs(cy-oy)<=oh/2+.1*u))
        for r in heads:
            s=r['value']['stem']
            if s is None:continue
            low,high=sorted([s['head_y'],s['free_y']])
            allowed &= ~((abs(cx-s['x'])<.4*u)&(cy>=low-.1*u)&(cy<=high+.1*u))
        # Whole-glyph support below the unchanged threshold already proves
        # exclusion. Only remaining candidate placements need mandatory-region
        # tests. Scores below threshold remain conservative upper bounds.
        yy,xx=np.where(allowed&(support>=.8)&(mass>=max(8,.1*t.sum())))
        for py,px in zip(yy,xx):
            original=float(support[py,px]);actual_patch=(ink*valid)[py:py+h,px:px+w];visible=valid[py:py+h,px:px+w]
            for top,bottom in [(0,h//2),(h//2,h)]:
                for lo,hi in [(0,w//2),(w//2,w)]:
                    region=t[top:bottom,lo:hi]
                    if region.sum()<.1*t.sum():continue
                    rm=float(np.sum(visible[top:bottom,lo:hi]*region))
                    if rm<max(6,.4*region.sum()):continue
                    ri=float(np.sum(actual_patch[top:bottom,lo:hi]*region));original=min(original,ri/rm)
            support[py,px]=original
        support[mass<max(8,.1*t.sum())]=1
        if not allowed.any():continue
        tested+=int(allowed.sum());support[~allowed]=-1;_,best,_,loc=cv2.minMaxLoc(support)
        if row['value']not in ranks or best>ranks[row['value']]['maximum_source_support']:ranks[row['value']]={k:v for k,v in row.items()if k!='ink'}|{'maximum_source_support':float(best),'source_box':[xa+loc[0],ya+loc[1],w,h]}
    raw_worst=max((r['maximum_source_support']for r in ranks.values()),default=1)
    # Ratios of integer ink masses are evaluated by float32 correlation.
    # Round the bound upward, so true .8 is not accepted as .79999995.
    worst=float(np.ceil(raw_worst*1_000_000)/1_000_000)
    return {'excluded':len(ranks)==8 and worst<.8,'largest_supported_glyph_fraction':worst,'raw_float32_bound':raw_worst,'outward_rounding_resolution':.000001,'reported_support_is_conservative_upper_bound_below_threshold':True,'lazy_mandatory_regions_preserve_threshold_verdict':True,'per_class_worst':list(ranks.values()),'tested_placements':tested,'threshold':.8,'actual_complete_beam_and_measured_stem_ink_only_masked':True,'independent_numeral_centers_outside_positive_owned_glyph_boxes':True,'owned_ones':ones,'owned_curves':curves,'owned_accidentals':owned_signs,'positive_head_count':len(heads),'finite_independent_printed_glyphs_only':True,'exact_overprinting_of_an_owned_glyph_not_certified':True,'ratio_not_inferred':True,'reference_used':False}
