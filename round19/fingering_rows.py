"""Distinguish a row of small fingerings from a lone tuplet numeral."""
import cv2,numpy as np
from accidental_shapes import normalize
from fingering_competitor import bank

def classify(ink):
    a=normalize(ink);da=cv2.distanceTransform(1-a,cv2.DIST_L2,3);rows=[]
    for digit,font,b,db in bank(ink.shape[0]):
        distance=float((db[a>0].mean()+da[b>0].mean())/2);iou=float(np.sum((a>0)&(b>0))/max(1,np.sum((a>0)|(b>0))))
        rows.append({'digit':digit,'font':font,'distance':distance,'iou':iou,'score':distance+2*(1-iou)})
    r=min(rows,key=lambda r:r['score']);return {**r,'accepted':r['distance']<.8 and r['iou']>.55}

def read(gray,beam,unit):
    direction=beam['attacks'][0]['heads'][0]['stem_direction'];sign=-1 if direction=='up' else 1
    xa=max(0,round(beam['x_start']-unit));xb=min(gray.shape[1],round(beam['x_end']+unit));yy=[beam['slope']*x+beam['intercept']for x in [xa,xb]]
    ya=max(0,round(min(yy)-4*unit));yb=min(gray.shape[0],round(max(yy)+4*unit));ink=(gray[ya:yb,xa:xb]<130).astype(np.uint8);_,labels,boxes,centers=cv2.connectedComponentsWithStats(ink);rows=[]
    for li,(x,y,w,h,area)in enumerate(boxes[1:],1):
        if not .25*unit<w<1.2*unit or not .6*unit<h<1.5*unit:continue
        cx=xa+centers[li][0];cy=ya+centers[li][1];gap=sign*(cy-(beam['slope']*cx+beam['intercept']))
        if not .35*unit<gap<3.5*unit:continue
        heads=[(a,h)for a in beam['attacks']for h in a['heads']if abs(h['head_center'][0]-cx)<.8*unit]
        if len(heads)!=1:continue
        c=classify((labels[y:y+h,x:x+w]==li).astype(np.uint8))
        if not c['accepted']:continue
        rows.append({'box':[xa+int(x),ya+int(y),int(w),int(h)],'center':[float(cx),float(cy)],'head_id':heads[0][1]['head_id'],'classification':c})
    # Multiple discrete fingerings tied to separate actual source heads;
    # never explain a lone accepted3 away as a fingering.
    valid=len(rows)>=3 and len({r['head_id']for r in rows})==len(rows)and len({r['classification']['digit']for r in rows})>=2
    return {'accepted_fingering_row':valid,'digits':rows,'reference_used':False}
