"""Prove complete tapered curves split only by a measured physical barline.

Whole source components are required on both sides; no glyph-sized box is
declared empty. Any extra attached numeral ink must still change the complete
component profile and defeat ownership. Exact overprinting is not certified.
"""
import itertools
import cv2,numpy as np

def read(gray,u,box,barlines):
    xa,ya,xb,yb=box;xa=max(0,xa-round(16*u));xb=min(gray.shape[1],xb+round(16*u));ya=max(0,ya-round(2*u));yb=min(gray.shape[0],yb+round(2*u))
    ink=(gray[ya:yb,xa:xb]<130).astype(np.uint8);gaps=[]
    for b in barlines:
        x,y,w,h=b['source_box']
        if b['support']<.9 or w>.3*u or not xa<x<x+w<xb:continue
        if not(y<=ya and y+h>=yb):continue
        aa,bb=max(x,xa),min(x+w,xb);ink[:,aa-xa:bb-xa]=0;gaps.append({'left':aa,'right':bb,'proof':b})
    if not gaps:return []
    _,labels,stats,_=cv2.connectedComponentsWithStats(ink);candidates=[]
    for li,(x,y,w,h,area)in enumerate(stats[1:],1):
        if x==0 or y==0 or x+w>=ink.shape[1]or y+h>=ink.shape[0]or w<.5*u or h<.15*u:continue
        yy,xx=np.where(labels==li);profile=[]
        for px in range(int(x),int(x+w)):
            ys=np.sort(yy[xx==px])
            if not len(ys)or np.max(np.diff(ys),initial=0)>1.1:break
            profile.append([int(xa+px),float(ya+np.median(ys)),int(len(ys))])
        if len(profile)!=w:continue
        candidates.append({'box':[int(xa+x),int(ya+y),int(w),int(h)],'profile':profile,'source_ink_pixels':int(area)})
    out=[]
    for gap in gaps:
        left=[c for c in candidates if c['box'][0]+c['box'][2]==gap['left']]
        right=[c for c in candidates if c['box'][0]==gap['right']]
        paired=[(a,b)for a in left for b in right if abs(a['profile'][-1][1]-b['profile'][0][1])<=.2*u]
        if len(paired)!=1:continue
        a,b=paired[0];profile=a['profile']+b['profile'];v=np.asarray(profile);width=int(v[-1,0]-v[0,0]+1)
        if not 1.5*u<width<32*u:continue
        t=(v[:,0]-v[0,0])/(width-1);poly=np.polyfit(t,v[:,1],2)
        if abs(poly[0])<1e-8:continue
        vertex=float(-poly[1]/(2*poly[0]));sag=float(abs(poly[0])/4);error=float(np.sqrt(np.mean((v[:,1]-np.polyval(poly,t))**2)));middle=float(np.median(v[(t>.25)&(t<.75),2]));ends=[int(v[0,2]),int(v[-1,2])]
        if not(.25<vertex<.75 and .2*u<sag<3*u and error<.1*u and np.percentile(v[:,2],95)<.45*u and max(ends)<=min(.2*u,.5*middle)):continue
        # Predicted ridge must actually touch both barline edges. A separated
        # floating digit cannot be joined across arbitrary white columns.
        if abs(a['profile'][-1][1]-b['profile'][0][1])>.2*u:continue
        x1,x2=int(v[0,0]),int(v[-1,0]);y1,y2=int(min(c['box'][1]for c in[a,b])),int(max(c['box'][1]+c['box'][3]for c in[a,b]));out.append({'box':[x1,y1,x2-x1+1,y2-y1],
            'full_actual_component_contiguous_thin_quadratic':True,'both_actual_ends_taper':True,'rms':error,'vertex':vertex,'bulge_spaces':sag/u,'endpoint_thickness':ends,
            'source_component_not_cut_at_window_boundary':True,'only_positive_barline_gap_excluded':gap,'complete_component_halves':[a,b],
            'every_nonbarline_column_independently_contiguous':True,'reference_used':False,'exact_overprinting_not_certified':True})
    return out
