"""Experimental source-only wavy-line proof; currently diagnostic, no edits."""
import cv2,numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from octave_lines import staff_lines
def read(gray,heads,staff,u):
    if len(heads)<3:return None
    xx=[h['center'][0]for h in heads];yy=[h['center'][1]for h in heads]
    if max(xx)-min(xx)>.4*u or max(yy)-min(yy)<2*u:return None
    x=float(np.mean(xx));xa,xb=round(x-2*u),round(x-.6*u);ya,yb=round(min(yy)-.5*u),round(max(yy)+.5*u)
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
    ink=gray[ya:yb,xa:xb]<140;profile=[];thickness=[];excluded=set()
    for sy in staff_lines(staff,x):excluded.update(range(round(sy-.15*u),round(sy+.15*u)+1))
    for y,row in enumerate(ink):
        px=np.flatnonzero(row)
        runs=np.split(px,np.flatnonzero(np.diff(px)>1)+1);runs=[p for p in runs if .07*u<=len(p)<=.65*u and .1*u<np.mean(p)<(xb-xa)-.2*u]
        if ya+y in excluded or len(runs)!=1:profile.append(None);thickness.append(None);continue
        px=runs[0]
        profile.append(float(np.mean(px)));thickness.append(len(px))
    valid=[i for i,p in enumerate(profile)if p is not None]
    if len(valid)<.65*len(profile)or max([b-a-1 for a,b in zip(valid,valid[1:])]or[0])>.4*u:return None
    if valid[0]>.45*u or len(profile)-1-valid[-1]>.45*u:return None
    a=np.interp(np.arange(len(profile)),valid,[profile[i]for i in valid]);sm=gaussian_filter1d(a,max(1,.055*u));peaks,_=find_peaks(sm,distance=max(2,round(.35*u)),prominence=.1*u);troughs,_=find_peaks(-sm,distance=max(2,round(.35*u)),prominence=.1*u)
    if min(len(peaks),len(troughs))<3:return None
    extrema=sorted([(int(i),'right')for i in peaks]+[(int(i),'left')for i in troughs])
    if any(a[1]==b[1]for a,b in zip(extrema,extrema[1:])):return None
    gaps=[b-a for a,b in zip(peaks,peaks[1:])]+[b-a for a,b in zip(troughs,troughs[1:])]
    if not gaps or any(not .45*u<gap<1.3*u for gap in gaps):return None
    amplitude=float(np.quantile(sm,.95)-np.quantile(sm,.05))
    if not .12*u<amplitude<.65*u:return None
    return {'source_box':[xa,ya,xb-xa,yb-ya],'actual_ink_row_fraction':len(valid)/len(profile),'extrema':extrema,'full_period_spaces':[float(g/u)for g in gaps],'horizontal_amplitude_spaces':amplitude/u,'median_stroke_thickness':float(np.median([thickness[i]for i in valid])),'source_profile_x':(sm+xa).tolist(),'source_y_start':ya,'reference_used':False,'performance_delay_claimed':False}
