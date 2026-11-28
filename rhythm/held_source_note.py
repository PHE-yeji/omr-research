"""Read a real unbeamed filled head, separate stem and augmentation dot."""
import cv2,numpy as np
from dual_stem_values import trace
from source_clock import head_ink
from ledger_pitch import read as ledger
from source_assignment import head_spans

def read(gray,head,staff,clef,spans,staff_index,unit):
    if not head_ink(gray,{'head':head},unit)['accepted']:return None
    up,down=trace(gray,head,unit,True),trace(gray,head,unit,False)
    if bool(up)==bool(down):return None
    stem=up or down;direction='up'if up else'down';x,y=head['center']
    xa=max(0,round(x+.65*unit));xb=min(gray.shape[1],round(x+2*unit));ya=max(0,round(y-.8*unit));yb=min(gray.shape[0],round(y+.6*unit))
    crop=(gray[ya:yb,xa:xb]<130).astype(np.uint8);_,labels,boxes,centers=cv2.connectedComponentsWithStats(crop);dots=[]
    for li,(xx,yy,w,h,area)in enumerate(boxes[1:],1):
        if xx==0 or yy==0 or xx+w>=crop.shape[1]or yy+h>=crop.shape[0]:continue
        if not .18*unit<w<.55*unit or not .18*unit<h<.55*unit or not .65<w/h<1.5 or area/(w*h)<.6:continue
        dots.append({'box':[xa+int(xx),ya+int(yy),int(w),int(h)],'area':int(area),'center':[xa+float(centers[li][0]),ya+float(centers[li][1])]})
    if len(dots)!=1:return None
    # Inspect the free tip outside the stem. For this isolated sustained
    # role a flag or neighboring beam is a reason to leave the value unknown.
    side=1 if up else -1;xx=stem['x'];fy=stem['free_y'];lx,rx=sorted([round(xx+side*.2*unit),round(xx+side*.95*unit)]);top,bottom=sorted([round(fy+(.25 if down else -.25)*unit),round(fy+(-2 if down else 2)*unit)])
    patch=(gray[max(0,top):min(gray.shape[0],bottom),max(0,lx):min(gray.shape[1],rx)]<130).astype(np.uint8)
    radius=float(cv2.distanceTransform(patch,cv2.DIST_L2,3).max())if patch.size else unit
    if radius>.16*unit:return None
    geometry=ledger(head,staff,clef,gray)
    if geometry['residual']>.35:return None
    index=geometry['index'];scope=head_spans(head['center'],staff_index,spans)
    if len(scope)>1:return None
    shift=spans[scope[0]]['octaves']if scope else 0
    return {'center':head['center'],'stem':stem,'stem_direction':direction,'dot':dots[0],'type':'quarter','dots':1,'written_quarter_duration':'3/2',
      'step':'CDEFGAB'[index%7],'written_octave':index//7,'octave':index//7+shift,'octave_scope':scope,'pitch_geometry':geometry,
      'flag_region_max_ink_radius_units':radius/unit,'basis':'actual_head_stem_dot_and_ledger_with_octave_scope','reference_used':False}
