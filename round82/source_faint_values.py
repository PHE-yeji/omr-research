"""Reread printed filled-note values for a measured backbone, without references."""
import cv2,numpy as np
from beam_graph import runs
from sloped_stacks import read as stack
from octave_lines import staff_lines
from source_clock import head_ink

from source_faint_stem import stem

def read(gray,head,staff,u,up,expected_type,expected_dots):
    if not head_ink(gray,{'head':head},u)['accepted']:return None
    ss=stem(gray,head,u,up)
    if ss is None:return None
    strokes=stack(gray,ss['x'],ss['free_y'],0,u);count=strokes['count']
    typename={0:'quarter',1:'eighth',2:'16th',3:'32nd',4:'64th'}.get(count)
    if typename!=expected_type:return None
    if count==0:
        # A filled head with a bare stem is a quarter only if no flag hooks
        # into its free end. Thin staff/slur strokes may cross the rectangle.
        side=1 if up else-1;x=ss['x'];fy=ss['free_y']
        xa,xb=sorted([round(x+side*.2*u),round(x+side*.95*u)])
        ya,yb=sorted([round(fy+(-.25 if up else .25)*u),round(fy+(2.3 if up else-2.3)*u)])
        patch=(gray[ya:yb,xa:xb]<140).astype(np.uint8)
        for sy in staff_lines(staff,x):
            a=max(0,round(sy-.12*u)-ya);b=min(patch.shape[0],round(sy+.12*u)+1-ya)
            if b>a:patch[a:b]=0
        if not patch.size or cv2.distanceTransform(patch,cv2.DIST_L2,3).max()>.12*u:return None
    x,y=head['center'];xa=round(x+.65*u);xb=round(x+2*u);ya=round(y-.8*u);yb=round(y+.6*u)
    patch=(gray[ya:yb,xa:xb]<130).astype(np.uint8);_,_,boxes,centers=cv2.connectedComponentsWithStats(patch);dots=[]
    for i,(xx,yy,w,h,area)in enumerate(boxes[1:],1):
        if xx==0 or yy==0 or xx+w>=patch.shape[1]or yy+h>=patch.shape[0]:continue
        if .18*u<w<.55*u and .18*u<h<.55*u and .65<w/h<1.5 and area/(w*h)>.6:dots.append([xa+int(xx),ya+int(yy),int(w),int(h)])
    if len(dots)!=expected_dots:return None
    return {'type':typename,'dots':dots,'stem':ss,'stack':strokes,'actual_source_pixels':True,'reference_used':False}
