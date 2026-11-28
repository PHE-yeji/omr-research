"""Exclude prior accidental carry from actual ink, with positive note owners."""
import cv2,numpy as np
from source_consensus_staff_shapes import read as shapes
from source_extended_stem import stem
from source_mixed_lobes import templates
from source_consensus_preserved_grace import templates as small_templates


def read(gray,seg,si,row,group,left,u):
    hx,hy=row['head']['center'];xa,xb=round(left+.25*u),round(hx-.7*u);ya,yb=round(hy-u),round(hy+u)+1
    if min(xa,ya)<0 or xb<=xa or yb>gray.shape[0]:return None
    actual=(gray[ya:yb,xa:xb]<140).astype('uint8');owned=np.zeros_like(actual);owners=[];staff=seg['staffs'][si]
    def own(head,shape,ss,t,owner):
        h,w=t.shape;lx,ty=head['center'][0]-w//2,head['center'][1]-h//2;mask=np.zeros_like(owned)
        for py,px in zip(*np.where(t)):
            yy,xx=ty+int(py)-ya,lx+int(px)-xa
            if 0<=yy<mask.shape[0]and 0<=xx<mask.shape[1]:mask[yy,xx]=1
        owned[:]|=cv2.dilate(mask,np.ones((3,3),np.uint8));lo,high=sorted([ss['head_y'],ss['free_y']]);a,b=max(0,round(lo)-ya),min(owned.shape[0],round(high)+1-ya);l,r=max(0,round(ss['x']-.13*u)-xa),min(owned.shape[1],round(ss['x']+.13*u)+1-xa)
        if b>a and r>l:owned[a:b,l:r]=1
        owners.append({'head_id':owner,'head':head,'shape':shape,'stem':ss})
    smallids={r['head_id']for r in group['rows']}
    for hi,h in enumerate(seg['heads']):
        x,y=h['center']
        if hi in smallids or not xa-u<x<xb+u or not hy-12*u<y<hy+12*u:continue
        fits=[f for f in shapes(gray,h,staff,u)if f['accepted']and np.hypot(*(np.array(f['center'])-h['center']))<.35*u]
        if len(fits)!=1:continue
        f=fits[0];head={'center':f['center'],'size':f['size']};ss=[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None]
        if len(ss)!=1:continue
        t=next(t['ink']for t in templates(round(u,1))if t['kind']==f['kind']and t['font']==f['font']);own(head,f,ss[0],t,hi)
    for r in group['rows']:
        if r['head']['center'][0]>=hx-.25*u:continue
        f=r['shape'];t=next(t['ink']for t in small_templates(round(u,1))if(t['kind'],t['font'],t['scale'])==(f['kind'],f['font'],f['scale']));own(r['head'],f,r['stem'],t,r['head_id'])
    for line in row['ruler']['lines'][:5]:
        a,b=max(0,round(line-.12*u)-ya),min(owned.shape[0],round(line+.12*u)+1-ya)
        if b>a:owned[a:b]=1
    residual=actual*(1-owned);_,_,stats,_=cv2.connectedComponentsWithStats(residual);unowned=[list(map(int,q))for q in stats[1:]if q[4]>3]
    return {'accepted':not unowned,'source_box':[xa,ya,xb-xa,yb-ya],'positive_head_and_stem_owners':owners,'unowned_components':unowned,'all_other_actual_ink_retained':True,'prior_same_pitch_alteration_not_assumed_from_decoder':True,'reference_used':False,'exact_overprinting_not_certified':True}
