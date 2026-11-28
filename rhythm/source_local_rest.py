"""Read actual rest glyphs around source x, including above-staff symbols."""
from source_rest_values import read as components
import cv2,numpy as np
from octave_lines import staff_lines
def read(gray,point,u):
    x,y=point;box=[max(0,x-2.3*u),max(0,y-5*u),min(gray.shape[1],x+2.3*u),min(gray.shape[0],y+5*u)]
    rows=[r for r in components(gray,box,u)if r['accepted']and abs(r['box'][0]+r['box'][2]/2-x)<1.5*u]
    return {'accepted':len(rows)==1,'candidates':rows,'source_search_box':box,'reference_used':False,'decoder_type_not_used':True}
def absence(gray,point,staff,u):
    x,y=point;xa,xb,ya,yb=round(x-.9*u),round(x+.9*u),round(y-5*u),round(y+5*u)
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
    ink=(gray[ya:yb,xa:xb]<130).astype('uint8');valid=np.ones_like(ink)
    for col in range(ink.shape[1]):
        for sy in staff_lines(staff,xa+col):
            lo,hi=max(0,round(sy-.12*u)-ya),min(len(ink),round(sy+.12*u)+1-ya)
            if hi>lo:valid[lo:hi,col]=0
    ink*=valid;fraction=float(ink.sum()/max(1,valid.sum()));radius=float(cv2.distanceTransform(ink,cv2.DIST_L2,3).max())
    return {'accepted':valid.mean()>.7 and fraction<.01 and radius<.1*u,'source_box':[xa,ya,xb-xa,yb-ya],'remaining_ink_fraction':fraction,'remaining_radius':radius,'visible_fraction':float(valid.mean()),'only_actual_staff_rows_masked':True,'reference_used':False}
