"""Diagnostic only: actual chord-side wavy stroke, no recognition edits."""
import json,sys
from pathlib import Path
import cv2,numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm')]
from octave_lines import staff_lines
source=ROOT/'round20/first-inference/baseline/page-04/source.png';g=cv2.imread(str(source),0);cache=ROOT/'round20/first-inference/page-04';s=json.loads((cache/'augmented-segmentation.json').read_text());b=json.loads((cache/'beam-graph.json').read_text());u=b['unit'];heads=[s['heads'][h]for h in [33,34,40]];x=float(np.mean([h['center'][0]for h in heads]));ys=[h['center'][1]for h in heads];xa,xb=round(x-2*u),round(x-.6*u);ya,yb=round(min(ys)-.8*u),round(max(ys)+.8*u);full=(g[ya:yb,xa:xb]<140).astype('uint8')*255
for y in staff_lines(s['staffs'][5],x):
    a=max(0,round(y-.12*u)-ya);z=min(full.shape[0],round(y+.12*u)+1-ya)
    if z>a:full[a:z]=0
clean=cv2.morphologyEx(full,cv2.MORPH_CLOSE,np.ones((round(.45*u),3),np.uint8));n,labels,stats,_=cv2.connectedComponentsWithStats(clean);rows=[]
for i,(xx,yy,w,h,area)in enumerate(stats[1:],1):
    if not .18*u<w<.9*u or h<2*u:continue
    component=(labels[yy:yy+h,xx:xx+w]==i);profile=[]
    for y in range(h):
        pixels=np.flatnonzero(component[y]);profile.append(float(np.mean(pixels))if len(pixels)else None)
    valid=[j for j,v in enumerate(profile)if v is not None]
    if len(valid)<.9*h:continue
    a=np.interp(np.arange(h),valid,[profile[j]for j in valid]);sm=gaussian_filter1d(a,max(1,.07*u));peaks,_=find_peaks(sm,distance=max(2,round(.3*u)),prominence=.08*u);troughs,_=find_peaks(-sm,distance=max(2,round(.3*u)),prominence=.08*u);rows.append({'box':[int(xa+xx),int(ya+yy),int(w),int(h)],'covered_chord_height':h/(max(ys)-min(ys)),'right_peaks':peaks.tolist(),'left_peaks':troughs.tolist(),'amplitude':float(sm.max()-sm.min()),'profile':sm.tolist(),'diagnostic_only':True})
cv2.imwrite(str(ROOT/'round27/arpeggio-source-detail.png'),cv2.resize(g[ya:yb,xa:round(x+.8*u)],None,fx=5,fy=5,interpolation=cv2.INTER_NEAREST));(ROOT/'round27/arpeggio-probe.json').write_text(json.dumps({'unit':u,'chord_head_centers':[h['center']for h in heads],'source_region':[xa,ya,xb,yb],'candidates':rows,'candidate_changed':False},indent=2));print(json.dumps([{k:v for k,v in r.items()if k!='profile'}for r in rows],indent=2))
