"""Verify a genuinely empty in-staff sign slot using actual staff ink.

This never clears a tied carry or a decoded same-measure accidental state.
The caller must independently establish the complete beam and pitch lattice.
"""
import cv2,numpy as np
from octave_lines import staff_lines

def read(gray,head,previous_attack,staff,unit):
    hx,hy=head['center'];ys=staff_lines(staff,hx)
    if not ys[0]-.1*unit<hy<ys[-1]+.1*unit:return None
    previous=previous_attack['heads']
    # Close same-level neighbours leave no full independent glyph window.
    if any(abs(h['head_center'][1]-hy)<2*unit for h in previous):return None
    xa=round(previous_attack['stem_x']+.2*unit);xb=round(hx-.75*unit);ya=round(hy-1.7*unit);yb=round(hy+1.7*unit)
    if xb-xa<1.1*unit or min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
    patch=(gray[ya:yb,xa:xb]<130).astype(np.uint8);removed=[]
    for sy in ys:
        aa=max(0,round(sy-.35*unit));bb=min(gray.shape[0],round(sy+.35*unit)+1);lx=max(0,round(hx-5*unit));rx=min(gray.shape[1],round(hx+5*unit));projection=np.sum(gray[aa:bb,lx:rx]<110,axis=1)
        if not projection.size or projection.max()<6*unit:return None
        hits=np.flatnonzero(projection>=projection.max()*.85);line=float(aa+hits.mean())
        if hits[-1]-hits[0]>.3*unit:return None
        lo=max(0,round(line-.12*unit)-ya);hi=min(patch.shape[0],round(line+.12*unit)+1-ya)
        if hi>lo:patch[lo:hi]=0;removed.append(line)
    _,_,boxes,_=cv2.connectedComponentsWithStats(patch);foreground=int(patch.sum())
    if foreground>.008*patch.size:return None
    if any(area>.04*unit*unit or w>.3*unit or h>.25*unit for x,y,w,h,area in boxes[1:]):return None
    return {'source_box':[xa,ya,xb-xa,yb-ya],'source_staff_rows_removed':removed,'remaining_ink_pixels':foreground,
            'remaining_ink_fraction':float(np.mean(patch)),'actual_source_pixels':True,'reference_used':False,
            'basis':'empty_pitch_level_sign_slot_after_independently_verified_long_staff_strokes'}
