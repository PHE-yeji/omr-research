"""Test actual rest-slot whitespace after independently fitted source symbols.

Only positive glyph footprints, actual measured stems/rails and staff rows are
excluded from evidence. No rest template, model class or reference is erased.
"""
import cv2,numpy as np,math
from source_mixed_lobes import fit as head_fit,templates as head_templates
from source_legacy_accidental_shapes import templates as accidental_templates
from octave_lines import staff_lines

def read(gray,point,staff,unit,notes,rails,signs,left_boundary,right_boundary):
    x,y=point;xa,xb,ya,yb=round(x-2.3*unit),round(x+2.3*unit),round(y-5*unit),round(y+5*unit)
    xa=max(xa,round(left_boundary+.2*unit));xb=min(xb,round(right_boundary-.2*unit))
    if xb-xa<unit:return None
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
    ink=(gray[ya:yb,xa:xb]<140).astype('uint8');valid=np.ones_like(ink);proofs=[]
    staff_proofs=[];shifts=[]
    for sy in staff_lines(staff,x):
        lx,rx=max(0,round(x-5*unit)),min(gray.shape[1],round(x+5*unit));top,bottom=max(0,round(sy-.35*unit)),min(gray.shape[0],round(sy+.35*unit)+1);projection=np.sum(gray[top:bottom,lx:rx]<110,axis=1)
        if not projection.size or projection.max()<6*unit:return None
        hits=np.flatnonzero(projection>=.85*projection.max())
        if hits[-1]-hits[0]>.3*unit:return None
        actual=top+float(hits.mean());shifts.append(actual-sy);staff_proofs.append({'predicted_y':sy,'actual_y':actual,'long_stroke_support_pixels':int(projection.max()),'source_box':[lx,top,rx-lx,bottom-top]})
    for col in range(valid.shape[1]):
        for sy,delta in zip(staff_lines(staff,xa+col),shifts):
            sy+=delta;lo=max(0,round(sy-.12*unit)-ya);hi=min(valid.shape[0],round(sy+.12*unit)+1-ya)
            if hi>lo:valid[lo:hi,col]=0
    def mask(footprint,left,top):
        lo,hi=max(xa,left),min(xb,left+footprint.shape[1]);a,b=max(ya,top),min(yb,top+footprint.shape[0])
        if hi>lo and b>a:valid[a-ya:b-ya,lo-xa:hi-xa]*=1-footprint[a-top:b-top,lo-left:hi-left]
    for r in notes:
        head=r['head'];hx,hy=head['center'];stem=r['value']['stem'];sx=stem['x'];low,high=sorted([stem['head_y'],stem['free_y']])
        if hx+unit>xa and hx-unit<xb and hy+unit>ya and hy-unit<yb:
            fits=[f for f in head_fit(gray,head,r['physical_staff'],unit)if f['accepted']and f['kind']=='filled'and np.hypot(*(np.array(f['center'])-head['center']))<.35*unit]
            if len(fits)!=1:return None
            f=fits[0];hm=next(t['ink']for t in head_templates(round(unit,1))if t['kind']=='filled'and t['font']==f['font']);hm=cv2.dilate(hm,np.ones((3,3),np.uint8));mask(hm,f['center'][0]-hm.shape[1]//2,f['center'][1]-hm.shape[0]//2);proofs.append({'kind':'complete_filled_head','head_id':r['head_id'],'fit':f})
        left,right=round(sx-.16*unit),round(sx+.16*unit)+1;top,bottom=round(low),round(high)+1
        if left<xb and right>xa and top<yb and bottom>ya:
            for xx in range(max(xa,left),min(xb,right)):
                a,b=max(ya,top),min(yb,bottom);valid[a-ya:b-ya,xx-xa]=0
            proofs.append({'kind':'measured_connected_stem','head_id':r['head_id'],'stem':stem})
    for rail in rails:
        for line in rail['stack']['actual_rails']:
            for xx in range(max(xa,round(line['x_start'])),min(xb,round(line['x_end'])+1)):
                cy=line['slope']*xx+line['intercept'];a=max(ya,round(cy-line['thickness']/2-.05*unit));b=min(yb,round(cy+line['thickness']/2+.05*unit)+1)
                if b>a:valid[a-ya:b-ya,xx-xa]=0
    for sig in signs.values():
        for glyph in [sig['glyph']]+sig.get('cancellation_prefix_glyphs',[]):
            gx,gy,gw,gh=glyph['box'];q=glyph['classification']
            if gx>=xb or gx+gw<=xa or gy>=yb or gy+gh<=ya:continue
            if q['distance']>=.6 or q['margin']<=.6:return None
            best=q['scores'][0];t=next(t for t in accidental_templates()if t['kind']==best['kind']and t['font']==best['font']);yy,xx=np.where(t['ink']);body=t['ink'][yy.min():yy.max()+1,xx.min():xx.max()+1];hm=(cv2.resize(body.astype('uint8')*255,(gw,gh),interpolation=cv2.INTER_AREA)>100).astype('uint8');hm=cv2.dilate(hm,np.ones((3,3),np.uint8));mask(hm,gx,gy);proofs.append({'kind':'independently_owned_accidental','head_id':sig['head_id'],'glyph':glyph})
    remaining=ink*valid;_,labels,boxes,_=cv2.connectedComponentsWithStats(remaining);area=int(remaining.sum());fraction=area/max(1,int(valid.sum()));radius=float(cv2.distanceTransform(remaining,cv2.DIST_L2,3).max());largest=max((int(b[4])for b in boxes[1:]),default=0)
    nominal_area_limit=.04*unit*unit;boundary_residual=False
    area_ok=largest<nominal_area_limit
    if not area_ok and largest<=math.ceil(nominal_area_limit)and radius<=1:
        near=cv2.dilate(1-valid,np.ones((3,3),np.uint8));borderline_labels=[i for i,box in enumerate(boxes[1:],1)if box[4]>=nominal_area_limit];boundary_residual=all(bool(np.all(near[labels==i]))for i in borderline_labels);area_ok=boundary_residual
    accepted=valid.mean()>.7 and fraction<.005 and radius<.1*unit and area_ok
    return {'accepted':bool(accepted),'source_box':[xa,ya,xb-xa,yb-ya],'unexplained_ink_pixels':area,'unexplained_ink_fraction':fraction,'unexplained_max_radius':radius,'largest_unexplained_component_pixels':largest,'unexplained_components':boxes[1:].tolist(),'unmasked_fraction':float(valid.mean()),'at_most_one_quantized_pixel_of_boundary_residual':boundary_residual,'nominal_component_area_limit':nominal_area_limit,'actual_long_staff_stroke_proofs':staff_proofs,'positive_source_symbol_footprints':proofs,'original_source_pixels_not_modified':True,'no_rest_ink_erased_as_rest':True,'reference_used':False}
