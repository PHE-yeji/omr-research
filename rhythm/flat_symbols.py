"""Read flat glyphs from counter plus tall left-stroke geometry in the scan.

This is a restricted visual recognizer, not a general accidental classifier.
Unknown or conflicting accidentals must remain explicit review items.
"""
import argparse,json
from pathlib import Path
import cv2,numpy as np

def detect(image,unit,heads=None):
    gray=cv2.imread(str(image),0) if isinstance(image,(str,Path)) else image
    ink=gray<140
    closed=cv2.morphologyEx(ink.astype(np.uint8)*255,cv2.MORPH_CLOSE,np.ones((max(2,round(.1*unit)),max(2,round(.1*unit))),np.uint8))
    contours,tree=cv2.findContours(closed,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
    if tree is None:return []
    flats=[]
    for i,hole in enumerate(contours):
        if tree[0][i][3]==-1:continue
        x,y,w,h=cv2.boundingRect(hole);area=cv2.contourArea(hole)
        if not .12*unit<=w<=.85*unit or not .18*unit<=h<=1.1*unit or area<.025*unit*unit:continue
        cx=x+w/2;cy=y+h/2
        if heads is not None and any(abs(hd['center'][0]-cx)<.65*unit and abs(hd['center'][1]-cy)<.65*unit for hd in heads):continue
        strokes=[]
        ascender=min(1.35*unit,max(.75*unit,1.6*h))
        for sx in range(max(0,round(cx-.9*unit)),max(0,round(cx-.12*unit))+1):
            if not .15*unit<cx-sx<.85*unit:continue
            ya=max(0,round(cy-ascender));yb=min(gray.shape[0],round(cy+.15*unit))
            patch=ink[ya:yb,max(0,sx-1):sx+2]
            if patch.size==0:continue
            profile=np.any(patch,axis=1)
            # A flat has its long ascender above the counter. A notehead,
            # fingering loop or random hole alone cannot establish this.
            if np.mean(profile)<.8:continue
            upper=ink[max(0,round(cy-ascender)):max(0,round(cy-.5*h)),max(0,sx-1):sx+2]
            if not upper.size or np.mean(np.any(upper,axis=1))<.8:continue
            strokes.append((float(np.mean(profile)),sx))
        if not strokes:continue
        support,sx=max(strokes)
        # The bulb must extend to the right of the ascender, with an outer
        # ink rim on the far side of the real counter.
        if not .15*unit<cx-sx<.85*unit:continue
        right=ink[max(0,y):min(gray.shape[0],y+h),min(gray.shape[1]-1,x+w-1):min(gray.shape[1],x+w+2)]
        if not right.size or np.mean(np.any(right,axis=1))<.55:continue
        # A natural sign can enclose a small staff-line-created counter, but
        # has a second descending stroke immediately beside the counter.
        descending=[]
        for rx in range(round(cx),min(gray.shape[1]-1,x+w+4)):
            p=ink[round(cy+.35*unit):round(cy+1.3*unit),max(0,rx-1):rx+2]
            if p.size:descending.append(float(np.mean(np.any(p,axis=1))))
        if descending and max(descending)>.82:continue
        flats.append({'kind':'flat','alter':-1,'counter_box':[x,y,w,h],
                      'stem_x':sx,'pitch_y':cy,'support':support,
                      'box':[round(sx-2),round(cy-1.8*unit),round(x+w+2-sx),round(2.5*unit)],
                      'basis':'real_counter_with_tall_left_ascender_and_right_bulb'})
    # Counters split by horizontal staff ink can yield duplicate detections.
    unique=[]
    for flat in sorted(flats,key=lambda a:a['support'],reverse=True):
        if any(abs(flat['stem_x']-old['stem_x'])<.3*unit and abs(flat['pitch_y']-old['pitch_y'])<.5*unit for old in unique):continue
        unique.append(flat)
    return sorted(unique,key=lambda a:(a['pitch_y'],a['stem_x']))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('image',type=Path);ap.add_argument('--unit',type=float,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    a=detect(args.image,args.unit);args.out.write_text(json.dumps(a,indent=2));print(json.dumps(a,indent=2))
