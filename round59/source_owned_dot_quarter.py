"""Read a filled dotted quarter after independently owning its isolated dot.

The augmentation dot can enter the old flag-hook test rectangle on a short
stem. Only the positively measured complete dot component is excluded there;
actual flag competition, stem, head and zero-stack gates use original pixels.
"""
import cv2, numpy as np
from source_competing_staff_shapes import read as shapes
from source_backbone_values import stem
from source_clock import head_ink
from source_shared_clock import source_dots
from source_fast_flags import read as flag
from sloped_stacks import read as stack
from octave_lines import staff_lines

def dot_component(gray, box, unit):
    x,y,w,h=box
    margin=max(2,round(.25*unit))
    xa,xb=max(0,x-margin),min(gray.shape[1],x+w+margin)
    ya,yb=max(0,y-margin),min(gray.shape[0],y+h+margin)
    ink=(gray[ya:yb,xa:xb]<130).astype(np.uint8)
    _,labels,stats,_=cv2.connectedComponentsWithStats(ink)
    candidates=[]
    for i,(xx,yy,ww,hh,area) in enumerate(stats[1:],1):
        if [xa+int(xx),ya+int(yy),int(ww),int(hh)]!=list(box):continue
        if xx==0 or yy==0 or xx+ww>=ink.shape[1] or yy+hh>=ink.shape[0]:continue
        if not .18*unit<ww<.55*unit or not .18*unit<hh<.55*unit or not .65<ww/hh<1.5 or area/(ww*hh)<=.6:continue
        yy1,xx1=np.where(labels==i)
        candidates.append({'box':list(box),'pixels':[[int(xa+a),int(ya+b)]for a,b in zip(xx1,yy1)],
                           'isolated_complete_component':True,'area':int(area)})
    return candidates[0]if len(candidates)==1 else None

def read(gray,head,staff,unit):
    physical=[p for p in shapes(gray,head,staff,unit)if p['accepted'] and np.hypot(*(np.array(p['center'])-head['center']))<.35*unit]
    if len(physical)!=1 or physical[0]['kind']!='filled' or not head_ink(gray,{'head':head},unit)['accepted']:return None
    dots=source_dots(gray,head,unit)
    if dots is None or len(dots)!=1:return None
    dot=dot_component(gray,dots[0],unit)
    if dot is None:return None
    # The legacy single-dot search can truncate a second augmentation dot
    # exactly at its right edge. Audit a wider original-pixel neighborhood;
    # ownership of one complete dot is not evidence that there is only one.
    hx,hy=head['center'];xa,xb=round(hx+.65*unit),round(hx+2.7*unit)
    ya,yb=round(hy-.9*unit),round(hy+.9*unit)
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
    _,_,stats,_=cv2.connectedComponentsWithStats((gray[ya:yb,xa:xb]<130).astype(np.uint8))
    extra=[]
    for x,y,w,h,area in stats[1:]:
        box=[xa+int(x),ya+int(y),int(w),int(h)]
        if box==dots[0]:continue
        if .18*unit<w<.55*unit and .18*unit<h<.55*unit and .65<w/h<1.5 and area/(w*h)>.6:
            extra.append(box)
    if extra:return None
    dot_audit={'source_box':[xa,ya,xb,yb],'extra_dot_components':extra}
    stems=[s for up in [True,False]if(s:=stem(gray,head,unit,up))is not None]
    if len(stems)!=1:return None
    s=stems[0];up=s['direction']=='up'
    if any(abs(x-s['x'])<=.2*unit for x,y in dot['pixels']):return None
    fp=flag(gray,head,staff,unit,up)
    if fp and fp['accepted']:return None
    strokes=stack(gray,s['x'],s['free_y'],0,unit)
    if strokes['count']!=0:return None
    side=1 if up else -1
    xa,xb=sorted([round(s['x']+side*.2*unit),round(s['x']+side*.95*unit)])
    ya,yb=sorted([round(s['free_y']+(-.25 if up else .25)*unit),round(s['free_y']+(2.3 if up else-2.3)*unit)])
    if min(xa,ya)<0 or xb>gray.shape[1] or yb>gray.shape[0]:return None
    patch=(gray[ya:yb,xa:xb]<140).astype(np.uint8)
    for sy in staff_lines(staff,s['x']):
        a=max(0,round(sy-.12*unit)-ya);b=min(patch.shape[0],round(sy+.12*unit)+1-ya)
        if b>a:patch[a:b]=0
    if not patch.size:return None
    before=float(cv2.distanceTransform(patch,cv2.DIST_L2,3).max())
    cleared=[]
    for x,y in dot['pixels']:
        if xa<=x<xb and ya<=y<yb:
            patch[y-ya,x-xa]=0;cleared.append([x,y])
    after=float(cv2.distanceTransform(patch,cv2.DIST_L2,3).max())
    if after>.12*unit:return None
    return {'type':'quarter','dots':1,'stem':s,'up':up,'beam_level':0,
            'shape_proof':physical[0],'dot_component':dot,'source_dots':dots,
            'wide_dot_ambiguity_audit':dot_audit,
            'source_flag_competition':fp,'source_stack':strokes,
            'bare_hook_proof':{'box':[xa,ya,xb,yb],'before_max_distance':before,'after_max_distance':after,
                               'unchanged_max_allowed':.12*unit,'only_owned_dot_pixels_excluded':cleared},
            'original_source_pixels_not_modified':True,'decoder_value_or_meter_used':False,'reference_used':False}
