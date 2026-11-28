"""Inventory actual vertical stems in a bounded physical staff interval."""
import cv2,numpy as np
from octave_lines import staff_lines
from source_competing_staff_shapes import read as shapes
from source_extended_stem import stem

def scan(gray,staff,bounds,unit):
    left,right=bounds
    center=(left+right)/2
    lines=staff_lines(staff,center)
    xa,xb=round(left+.3*unit),round(right-.3*unit)
    ya,yb=max(0,round(lines[0]-5*unit)),min(gray.shape[0],round(lines[-1]+5*unit))
    ink=(gray[ya:yb,xa:xb]<140).astype(np.uint8)
    wide=cv2.dilate(ink,np.ones((1,3),np.uint8))
    opened=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((round(2.4*unit),1),np.uint8))
    _,_,boxes,_=cv2.connectedComponentsWithStats(opened)
    result=[]
    for xx,yy,w,h,area in boxes[1:]:
        if h<2.4*unit:continue
        result.append({'box':[xa+int(xx),ya+int(yy),int(w),int(h)],
                       'x':xa+float(xx+(w-1)/2),'area':int(area),
                       'touches_crop':bool(xx==0 or yy==0 or xx+w>=ink.shape[1]or yy+h>=ink.shape[0])})
    return {'stems':result,'source_box':[xa,ya,xb,yb],
            'horizontal_dilation_pixels':3,'minimum_vertical_extent_spaces':2.4,'reference_used':False}

def end_shapes(gray,staff,component,unit,up):
    x,y,w,h=component['box']
    cx=component['x']+(-.5 if up else .5)*unit
    cy=y+h-1-.2*unit if up else y+.2*unit
    head={'center':[cx,cy],'size':[1.2*unit,.8*unit]}
    results=[]
    for p in shapes(gray,head,staff,unit):
        if not p['accepted']:continue
        q={'center':p['center'],'size':p['size']}
        proof=stem(gray,q,unit,up)
        if proof is None or abs(proof['x']-component['x'])>.25*unit:continue
        low,high=sorted([proof['head_y'],proof['free_y']])
        overlap=max(0,min(high,y+h)-max(low,y))
        if overlap<.8*(high-low)or overlap<.75*h:continue
        results.append({'head':q,'shape_proof':p,'stem':proof})
    return results

def read(gray,staff,bounds,unit,rows,up):
    inventory=scan(gray,staff,bounds,unit);results=[];owned=set();valid=True
    for c in inventory['stems']:
        x,y,w,h=c['box']
        if c['touches_crop']or w>.45*unit:
            results.append({**c,'reason':'cropped_or_broad_vertical_object'});valid=False;continue
        found=[]
        for r in rows:
            s=r['value']['stem'];lo,hi=sorted([s['head_y'],s['free_y']]);overlap=max(0,min(hi,y+h)-max(lo,y))
            if abs(s['x']-c['x'])<.25*unit and overlap>.8*(hi-lo)and overlap>.75*h:found.append(r)
        if len(found)==1:
            r=found[0]
            if r['id']in owned:valid=False
            owned.add(r['id']);results.append({**c,'selected_role_id':r['id']});continue
        if found:
            results.append({**c,'reason':'multiple_selected_roles_on_vertical_object'});valid=False;continue
        actual=end_shapes(gray,staff,c,unit,not up);rivals=end_shapes(gray,staff,c,unit,up)
        if len(actual)!=1 or rivals:
            results.append({**c,'reason':'independent_opposite_stem_not_unique','opposite':actual,'same_direction':rivals});valid=False;continue
        results.append({**c,'opposite_actual_stem':actual[0]})
    if owned!={r['id']for r in rows}:valid=False
    return {**inventory,'objects':results,'selected_roles_owned':sorted(owned),
            'all_actual_selected_direction_stems_owned':valid,'complete_score_or_other_voices_certified':False}
