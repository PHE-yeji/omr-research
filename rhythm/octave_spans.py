"""Retain existing octave evidence and validate short printed terminal hooks.

Some typeset 8va hooks are shorter than half a staff space. A narrow vertical
stroke attached to the actual final dash can close a line; digit identity and
dash tracing still come from the independent original detector.
"""
import cv2
import numpy as np
from octave_lines import detect as original_detect,staff_lines
from beam_graph import runs


def detect(image,segmentation,staves_per_system=2):
    gray=cv2.imread(str(image),0)if isinstance(image,(str,bytes))or hasattr(image,'read_bytes')else image
    spans=original_detect(image,segmentation,staves_per_system)
    for span in spans:
        if span['confirmed']or span['status']!='review_unclosed':continue
        # The terminal hook's actual direction is stronger evidence than
        # whichever adjacent staff is slightly nearer to a high floating line.
        # Include a short dashed vertical terminal after the final dash.
        unit=span['unit'];last=span['dash_boxes'][-1];line_y=span['slope']*(last[0]+last[2]/2)+span['intercept']
        xa=max(0,round(last[0]-.2*unit));xb=min(gray.shape[1],round(last[0]+last[2]+2*unit))
        ya=max(0,round(line_y-2.3*unit));yb=min(gray.shape[0],round(line_y+2.3*unit))
        mask=(gray[ya:yb,xa:xb]<130).astype(np.uint8)*255
        mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((max(2,round(.6*unit)),1),np.uint8))
        vertical=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((max(3,round(.3*unit)),1),np.uint8))
        _,_,boxes,_=cv2.connectedComponentsWithStats(vertical);choices=[]
        for xx,yy,w,h,area in boxes[1:]:
            if w>.3*unit or not .3*unit<h<2.3*unit:continue
            x=xa+int(xx);y=ya+int(yy);expected=span['slope']*x+span['intercept']
            for direction in[1,-1]:
                edge=y if direction==1 else y+h
                if abs(edge-expected)>.25*unit:continue
                mid=(span['x_start']+x)/2;ly=span['slope']*mid+span['intercept']
                for si,staff in enumerate(segmentation['staffs']):
                    ys=staff_lines(staff,mid);distance=ys[0]-ly if direction==1 else ly-ys[-1]
                    if .5*unit<distance<14*unit:choices.append((distance,si,direction,[x,y,int(w),int(h)]))
        if choices:
            _,si,direction,box=min(choices,key=lambda a:a[0])
            span.update(hook_box=box,x_end=box[0]+box[2],status='closed',confirmed=True,
                        staff_index=si,direction=direction,octaves=direction,
                        hook_direction_controls_staff_assignment=True,
                        source=span['source']+'_actual_terminal_hook_direction')
            continue
        unit=span['unit'];last=span['dash_boxes'][-1]
        xa=max(0,round(last[0]-.35*unit));xb=min(gray.shape[1],round(last[0]+last[2]+.6*unit))
        xmid=last[0]+last[2]/2;line_y=span['slope']*xmid+span['intercept']
        ya=max(0,round(line_y-.25*unit));yb=min(gray.shape[0],round(line_y+unit)if span['direction']==1 else round(line_y+.25*unit))
        if span['direction']==-1:ya=max(0,round(line_y-unit))
        choices=[]
        for x in range(xa,xb):
            for a,b in runs(gray[ya:yb,x]<130):
                top=ya+a;bottom=ya+b;expected=span['slope']*x+span['intercept']
                attached=abs((top if span['direction']==1 else bottom)-expected)<.22*unit
                extent=(bottom-expected)if span['direction']==1 else(expected-top)
                if attached and .30*unit<extent<1.1*unit:
                    choices.append((extent,x,top,bottom))
        if not choices:continue
        extent,x,top,bottom=max(choices)
        # Require a thin hooked leg, not a wide text/beam blob touching a dash.
        near=[c for c in choices if abs(c[1]-x)<.5*unit and c[0]>.8*extent]
        width=max(c[1]for c in near)-min(c[1]for c in near)+1
        if width>.3*unit:continue
        span.update(hook_box=[min(c[1]for c in near),top,width,bottom-top],x_end=x+1,
                    status='closed',confirmed=True,short_hook_actual_pixel_evidence=True,
                    source=span['source']+'_short_terminal_hook')
    for span in reversed(sorted(spans,key=lambda s:(s['staff_index'],s['x_start']))):
        if span['status']!='open_at_system_edge':continue
        next_spans=[s for s in spans if s['staff_index']==span['staff_index']+staves_per_system and s['direction']==span['direction']and s['confirmed']]
        if len(next_spans)==1:span.update(confirmed=True,continuation_to_staff=next_spans[0]['staff_index'])
    return spans
