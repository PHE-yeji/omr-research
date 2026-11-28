"""Measure an attached long stem without the old twelve-space cutoff.

An observed end and almost-complete actual pixel path are mandatory. A long
stem has no value until its independent complete rail/flag proof is supplied.
"""
import numpy as np
def stem(gray,head,u,up):
    cx,cy=head['center'];side=1 if up else-1;half=head['size'][0]/2;choices=[]
    for x in range(round(cx+side*half-.24*u),round(cx+side*half+.24*u)+1):
        miss=last=0
        for d in range(round(32*u)):
            y=round(cy+(-d if up else d))
            if not 0<=y<gray.shape[0]or not 1<=x<gray.shape[1]-1:break
            if np.any(gray[y,x-1:x+2]<120):miss=0;last=d
            else:
                miss+=1
                if miss>max(1,round(.1*u)):break
        if not 2.4*u<last<31.8*u:continue
        yy=np.arange(round(min(cy,cy+(-last if up else last))),round(max(cy,cy+(-last if up else last)))+1);support=float(np.any(gray[yy,x-1:x+2]<120,axis=1).mean())
        if support>=.985:choices.append((x,last,support))
    if not choices:return None
    longest=max(q[1]for q in choices);near=[q for q in choices if q[1]>=longest-.15*u];x=float(np.median([q[0]for q in near]));d=float(np.median([q[1]for q in near]))
    if side*(x-cx)<.25*u:return None
    return {'x':x,'head_y':cy,'free_y':cy+(-d if up else d),'length_spaces':d/u,'direction':'up'if up else'down','actual_path_support':min(q[2]for q in near),'observed_end_before_search_bound':True,'search_limit_spaces':32}
