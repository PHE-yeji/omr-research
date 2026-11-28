"""Actual two stems and absence of a thick up-stem flag, with thin slur ink."""
import cv2,numpy as np
from dual_stem_values import trace
from octave_lines import staff_lines
from source_clock import head_ink
from sloped_stacks import read as stack
from beam_graph import physical_line

def read(gray,head,staff,beam,unit):
    up=trace(gray,head,unit,True);down=trace(gray,head,unit,False)
    if not up or not down or not head_ink(gray,{'head':head},unit)['accepted']:return None
    # Down stem must actually join its ordinary beamed stream.
    aa=beam['attacks'];x1=min(a['stem_x']for a in aa);x2=max(a['stem_x']for a in aa)
    rail=physical_line((gray<110).astype(np.uint8)*255,[x1,beam['slope']*x1+beam['intercept'],x2,beam['slope']*x2+beam['intercept']],unit)
    if rail is None:return None
    v=stack(gray,down['x'],rail['slope']*down['x']+rail['intercept'],rail['slope'],unit)
    if v['count']<1:return None
    if abs(down['free_y']-(rail['slope']*down['x']+rail['intercept']))>1.4*unit:return None
    xa=max(0,round(up['x']+.2*unit));xb=min(gray.shape[1],round(up['x']+.95*unit));ya=max(0,round(up['free_y']-.25*unit));yb=min(gray.shape[0],round(up['free_y']+2.3*unit))
    ink=(gray[ya:yb,xa:xb]<140).astype(np.uint8)
    for sy in staff_lines(staff,up['x']):
        a=max(0,round(sy-.12*unit)-ya);b=min(ink.shape[0],round(sy+.12*unit)+1-ya)
        if b>a:ink[a:b]=0
    fraction=float(np.mean(ink))if ink.size else 1;radius=float(cv2.distanceTransform(ink,cv2.DIST_L2,3).max())if ink.size else unit
    # Sparse thin crossing slur is permitted; a broad hooked flag is not.
    if fraction>.08 or radius>.10*unit:return None
    return {'up_stem':up,'down_stem':down,'actual_down_rail':rail,'actual_down_stack':v,'up_flag_region':[xa,ya,xb-xa,yb-ya],
            'up_flag_region_ink_fraction':fraction,'up_flag_region_max_ink_radius_units':radius/unit,'duration_quarters':'1',
            'basis':'filled_shared_head_two_stems_with_unflagged_up_stem','reference_used':False}
