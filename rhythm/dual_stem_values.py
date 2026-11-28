"""Narrow pixel proof of a filled shared head's unflagged down-stem.

This does not change one-to-one assignment. A second logical role may borrow
the established head only after both actual stems and the short voice's
complete beam are proved. No score names, note counts or pitches are built in.
"""
import cv2,numpy as np
from beam_graph import runs,physical_line
from beam_groups import stroke_stack
from octave_lines import staff_lines
from source_clock import head_ink

def trace(gray,head,unit,up):
    cx,cy=head['center'];half=head['size'][0]/2;side=1 if up else -1
    choices=[]
    for x in range(round(cx+side*half-.24*unit),round(cx+side*half+.24*unit)+1):
        miss=0;last=0
        for d in range(round(5*unit)):
            y=round(cy+(-d if up else d))
            if not 0<=y<gray.shape[0] or not 1<=x<gray.shape[1]-1:break
            if np.any(gray[y,x-1:x+2]<120):miss=0;last=d
            else:
                miss+=1
                if miss>max(1,round(.1*unit)):break
        if last>2.4*unit:choices.append((x,last))
    if not choices:return None
    longest=max(d for x,d in choices);near=[(x,d)for x,d in choices if d>=longest-.15*unit]
    x=float(np.median([x for x,d in near]));d=float(np.median([d for x,d in near]))
    if side*(x-cx)<.25*unit:return None
    return {'x':x,'head_y':cy,'free_y':cy+(-d if up else d),'length_spaces':d/unit}

def read(gray,assignment,staff,beam,unit):
    head=assignment['head'];up=trace(gray,head,unit,True);down=trace(gray,head,unit,False)
    if not up or not down:return None
    if not head_ink(gray,assignment,unit)['accepted']:return None
    ink=(gray<110).astype(np.uint8)*255
    x1,x2=beam['x_start'],beam['x_end']
    rail=physical_line(ink,[x1,beam['slope']*x1+beam['intercept'],x2,beam['slope']*x2+beam['intercept']],unit)
    if rail is None:return None
    y=beam['slope']*up['x']+beam['intercept']
    stack=stroke_stack(gray,up['x'],y,y,unit)
    if stack['count']<1:return None
    # A down-stem flag attaches on the left. Require actual clean paper on
    # that side throughout the free-end region after thin staff rows only.
    # Fingering on the opposite side is not a flag attached to this stem.
    xa=max(0,round(down['x']-.95*unit));xb=round(down['x']-.2*unit)
    ya=max(0,round(down['free_y']-2.3*unit));yb=min(gray.shape[0],round(down['free_y']+.25*unit))
    patch=(gray[ya:yb,xa:xb]<140).astype(np.uint8)
    for sy in staff_lines(staff,down['x']):
        a=max(0,round(sy-.12*unit)-ya);b=min(patch.shape[0],round(sy+.12*unit)+1-ya)
        if b>a:patch[a:b]=0
    support=float(np.mean(patch))if patch.size else 1
    if support>.025:return None
    return {'up_stem':up,'down_stem':down,'up_beam_count':stack['count'],
        'up_stroke_evidence':stack,'actual_beam_rail':rail,
        'down_flag_side_clear_box':[xa,ya,xb-xa,yb-ya],
        'down_flag_side_ink_fraction':support,'down_value':'quarter',
        'actual_source_pixels':True,'reference_used':False}
