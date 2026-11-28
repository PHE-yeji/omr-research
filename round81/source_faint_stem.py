"""Measure a mostly dark stem with a complete, slightly lighter pixel path.

Scanned thin strokes may contain isolated antialiased rows above120. Require
almost every row below140, at least94% below120, and an observed actual end.
"""
import numpy as np

def stem(gray,head,u,up):
    cx,cy=head['center'];side=1 if up else-1;half=head['size'][0]/2;choices=[]
    for x in range(round(cx+side*half-.24*u),round(cx+side*half+.24*u)+1):
        miss=last=0
        for d in range(round(32*u)):
            y=round(cy+(-d if up else d))
            if not 0<=y<gray.shape[0]or not 1<=x<gray.shape[1]-1:break
            if np.any(gray[y,x-1:x+2]<140):miss=0;last=d
            else:
                miss+=1
                if miss>max(1,round(.1*u)):break
        if not 2.4*u<last<31.8*u:continue
        yy=np.arange(round(min(cy,cy+(-last if up else last))),round(max(cy,cy+(-last if up else last)))+1)
        values=np.min(gray[yy,x-1:x+2],axis=1);light=float(np.mean(values<140));dark=float(np.mean(values<120))
        if light>=.985 and dark>=.94:choices.append((x,last,light,dark))
    if not choices:return None
    longest=max(q[1]for q in choices);near=[q for q in choices if q[1]>=longest-.15*u];x=float(np.median([q[0]for q in near]));d=float(np.median([q[1]for q in near]))
    if side*(x-cx)<.25*u:return None
    return {'x':x,'head_y':cy,'free_y':cy+(-d if up else d),'length_spaces':d/u,'direction':'up'if up else'down',
        'actual_path_support':min(q[2]for q in near),'dark120_path_support':min(q[3]for q in near),'complete_path_threshold':140,
        'mostly_dark_threshold':120,'observed_end_before_search_bound':True,'search_limit_spaces':32,'reference_used':False}
