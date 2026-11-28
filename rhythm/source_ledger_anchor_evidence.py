"""Bound a low-ledger pitch with five actual staff lines and a close ledger.

A single short ledger is not extrapolated on its own: its measured spacing
must agree with five independently reread continuous staff strokes, and the
head may be no more than one-and-a-quarter spaces from that real anchor.
"""
import numpy as np
from octave_lines import staff_lines

def read(gray,head,staff,clef,geometry):
    ev=geometry['evidence'];anchors=ev.get('ledger_strokes',[])
    if len(anchors)!=1 or ev.get('rejected_fit')or ev.get('requires_review'):return None
    x,y=head['center'];ys=staff_lines(staff,x);unit=(ys[-1]-ys[0])/4;xx1=max(0,round(x-5*unit));xx2=min(gray.shape[1],round(x+5*unit));observed=[]
    for sy in ys:
        ya=max(0,round(sy-.35*unit));yb=min(gray.shape[0],round(sy+.35*unit)+1);projection=np.sum(gray[ya:yb,xx1:xx2]<110,axis=1)
        if not projection.size or projection.max()<6*unit:return None
        hits=np.flatnonzero(projection>=projection.max()*.85)
        if not hits.size or hits[-1]-hits[0]>.3*unit:return None
        observed.append(float(ya+np.mean(hits)))
    ruler,origin=map(float,np.polyfit(np.arange(5),observed,1));error=max(abs(v-origin-ruler*i)for i,v in enumerate(observed))
    if not .9*unit<ruler<1.1*unit or error>.1*unit:return None
    anchor=anchors[0]
    if abs(y-anchor['y'])>1.25*ruler or not 1<=anchor['level']<=3:return None
    side=-1 if y<observed[0]else 1 if y>observed[-1]else 0
    if not side:return None
    boundary=observed[0]if side<0 else observed[-1]
    if abs(abs(anchor['y']-boundary)-anchor['level']*ruler)>.12*ruler:return None
    sign,line,octave=clef;ref={'G':32,'F':24,'C':28}[sign]-2*(line-1)+7*octave
    raw=ref+(observed[-1]-y)/(ruler/2)
    if abs(raw-round(raw))>.25 or abs(raw-geometry['raw_index'])>.15 or round(raw)!=geometry['index']:return None
    return {'actual_staff_lines':observed,'staff_ruler':ruler,'staff_fit_error':error,'source_ledger':anchor,
            'head_distance_from_ledger_spaces':abs(y-anchor['y'])/ruler,'independent_staff_raw_index':raw,
            'actual_source_pixels':True,'reference_used':False,'basis':'one_near_actual_ledger_agrees_with_five_long_staff_strokes'}
