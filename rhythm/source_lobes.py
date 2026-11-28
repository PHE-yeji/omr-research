"""Locate real head lobes inside a tall, merged source segmentation blob.

The number of lobes is measured in scan pixels. No chord size, pitch interval,
or decoder note count is supplied to this detector.
"""
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks


def locate(gray,head,unit):
    x,y=head['center'];w,h=head.get('size',[unit,unit])
    if h<1.2*unit:return [{'center':head['center'],'basis':'original_segmented_head'}]
    xa=max(0,round(x-.85*unit));xb=min(gray.shape[1],round(x+.85*unit))
    ya=max(0,round(y-.7*h));yb=min(gray.shape[0],round(y+.7*h)+1)
    if xa>=xb or ya>=yb:return []
    # Remove long staff strokes using a wider horizontal context. The short
    # ledgers and ellipse lobes remain; smoothing bridges removed staff rows.
    lx=max(0,round(x-4*unit));rx=min(gray.shape[1],round(x+4*unit))
    ink=(gray[ya:yb,lx:rx]<150).astype(np.uint8)*255
    lines=cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((1,max(3,round(3*unit))),np.uint8))
    clean=cv2.subtract(ink,lines)[:,xa-lx:xb-lx]>0
    profile=gaussian_filter1d(clean.sum(axis=1).astype(float),max(1,.13*unit))
    peaks,_=find_peaks(profile,distance=max(1,round(.65*unit)),prominence=max(2,.18*profile.max()))
    peaks=[int(p)for p in peaks if profile[p]>.35*unit]
    if len(peaks)<2:return [{'center':head['center'],'basis':'original_segmented_head'}]
    out=[]
    for pi,p in enumerate(peaks):
        band=clean[max(0,p-round(.18*unit)):min(clean.shape[0],p+round(.18*unit)+1)]
        weights=band.sum(axis=0);columns=np.flatnonzero(weights>=max(weights)*.6)
        if columns.size<.4*unit:continue
        cx=xa+float(np.mean(columns))
        # The widest row of a tilted oval is above its pitch centre. Use the
        # full lobe's ink moment, separated at neighbouring peak midpoints.
        start=max(0,round(p-.3*unit))
        stop=min(clean.shape[0],round((p+peaks[pi+1])/2+.2*unit)if pi+1<len(peaks)else round(p+.9*unit))
        weights_y=np.maximum(0,clean[start:stop].sum(axis=1)-.15*unit)
        cy=ya+float(np.average(np.arange(start,stop),weights=weights_y))if weights_y.sum()else ya+p
        out.append({'center':[cx,float(cy)],'basis':'source_ink_lobe_after_long_staff_removal',
                    'source_box':[xa,ya,xb-xa,yb-ya],'smoothed_ink_width':float(profile[p])})
    return out if len(out)>=2 else [{'center':head['center'],'basis':'original_segmented_head'}]
