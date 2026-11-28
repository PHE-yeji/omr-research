"""Narrow topology proof for a worn natural with disconnected stem fragments.

Require two broad staggered crossbars and independently visible upper-left,
middle-left and lower-right stem fragments. Absence of a model accidental is
never evidence. This reader does not consult pitch, key or a reference score.
"""
import itertools
import cv2,numpy as np

def read(gray,center,unit,left=None):
    hx,hy=center;xa=max(0,round(max(hx-2.6*unit,left or 0)));xb=min(gray.shape[1],round(hx-.58*unit))
    ya=max(0,round(hy-1.6*unit));yb=min(gray.shape[0],round(hy+1.5*unit))
    if xb<=xa or yb<=ya:return None
    # Wide horizontal strokes are staff/ledger lines, retained only in the
    # audit box; they must not supply a lower stem fragment.
    lx=max(0,xa-round(4*unit));rx=min(gray.shape[1],xb+round(4*unit))
    full=(gray[ya:yb,lx:rx]<150).astype(np.uint8)*255
    lines=cv2.morphologyEx(full,cv2.MORPH_OPEN,np.ones((1,round(3*unit)),np.uint8))
    clean=cv2.subtract(full,lines)[:,xa-lx:xb-lx]>0
    # Find substantial horizontal glyph lobes, joining only adjacent rows
    # with broad ink. A missing stem is not drawn in or morphologically filled.
    broad=cv2.morphologyEx(clean.astype(np.uint8),cv2.MORPH_OPEN,np.ones((1,max(3,round(.40*unit))),np.uint8))
    count,labels,stats,centers=cv2.connectedComponentsWithStats(broad)
    bars=[]
    for box in stats[1:]:
        x,y,w,h,area=map(int,box)
        if .4*unit<=w<=1.1*unit and .12*unit<=h<=.6*unit and area>.09*unit*unit:bars.append((x,y,w,h))
    possible=[]
    for first,second in itertools.combinations(bars,2):
        if first[1]>second[1]:first,second=second,first
        x1,y1,w1,h1=first;x2,y2,w2,h2=second
        if not .6*unit<(y2+h2/2)-(y1+h1/2)<1.35*unit:continue
        if abs((x1+w1/2)-(x2+w2/2))>.3*unit:continue
        if abs((ya+y1+h1/2+ya+y2+h2/2)/2-hy)>.4*unit:continue
        # Both crossbars must be dense actual ink, rather than sparse ledger
        # residues. Their left/right edges locate independent stem fragments.
        if min(clean[y1:y1+h1,x1:x1+w1].mean(),clean[y2:y2+h2,x2:x2+w2].mean())<.65:continue
        leftx=round((x1+x2)/2)+1;rightx=round((x1+w1+x2+w2)/2)-2
        def fragment(cx,top,bottom):
            a=max(0,round(top));b=min(clean.shape[0],round(bottom))
            patch=clean[a:b,max(0,cx-2):min(clean.shape[1],cx+3)]
            if not patch.size:return 0
            return int(np.count_nonzero(np.any(patch,axis=1)))
        ul=fragment(leftx,y1-.5*unit,y1-.1*unit)
        ur=fragment(rightx,y1-.5*unit,y1-.1*unit)
        ml=fragment(leftx,y1+h1+.05*unit,y2-.05*unit)
        lr=fragment(rightx,y2+h2+.05*unit,y2+h2+.4*unit)
        ll=fragment(leftx,y2+h2+.05*unit,y2+h2+.4*unit)
        if ul<max(2,.10*unit)or ml<max(3,.12*unit)or lr<max(2,.08*unit):continue
        if ur>=ul*.5 or ll>=lr*.75:continue
        possible.append({'kind':'natural','alter':0,'actual_source_pixels':True,
            'box':[xa,ya,xb-xa,yb-ya],'crossbars':[[xa+x,ya+y,w,h]for x,y,w,h in[first,second]],
            'upper_left_fragment_rows':ul,'upper_right_competing_rows':ur,'middle_left_fragment_rows':ml,
            'lower_right_fragment_rows':lr,'lower_left_competing_rows':ll,'reference_used':False,
            'method':'two_crossbars_with_asymmetric_actual_stem_fragments'})
    return possible[0]if len(possible)==1 else None
