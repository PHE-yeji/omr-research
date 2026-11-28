"""Prove one secondary beam hook from its actual ink, stem contact and gap."""
import cv2,numpy as np
from beam_graph import runs
from sloped_stacks import read as stack

def read(gray,note,neighbor,primary,unit):
    v,w=note['value'],neighbor['value']
    if v['beam_level']!=2 or w['beam_level']!=1 or v['up']!=w['up']:return None
    sx,ox=v['stem']['x'],w['stem']['x'];side=-1 if ox<sx else 1;slope=primary['slope'];py=slope*sx+primary['intercept'];ss=stack(gray,sx,py,slope,unit);other=stack(gray,ox,slope*ox+primary['intercept'],slope,unit)
    if ss['count']!=2 or other['count']!=1 or ss['sample_side']!=side:return None
    stripes=sorted(ss['strokes'],key=lambda r:r['y']);main,extra=(stripes if v['up']else stripes[::-1])
    if abs(main['y']-py)>.35*unit or not .4*unit<abs(extra['y']-main['y'])<1.2*unit:return None
    intercept=extra['y']-slope*sx;xs=list(range(round(sx+side*.25*unit),round(ox-side*.25*unit),side));hits=[];centres=[]
    for x in xs:
        y=slope*x+intercept;ya=max(0,round(y-unit));yb=min(gray.shape[0],round(y+unit));rr=[(ya+(a+b-1)/2,b-a)for a,b in runs(gray[ya:yb,x]<130)if .22*unit<=b-a<=.85*unit and ya+a<=y<=ya+b]
        hits.append(bool(rr));centres.append(min(rr,key=lambda r:abs(r[0]-y))if rr else None)
    rr=runs(np.array(hits))
    if not rr or rr[0][0]!=0:return None
    a,b=rr[0];length=b-a
    if not .6*unit<=length<=1.8*unit or len(xs)-b<.5*unit or any(q-p>.2*unit for p,q in rr[1:]):return None
    selected=[(xs[i],*centres[i])for i in range(a,b)];sl,ic=map(float,np.polyfit([r[0]for r in selected],[r[1]for r in selected],1))
    if abs(sl-slope)>.12 or np.quantile([abs(y-sl*x-ic)for x,y,t in selected],.9)>.12*unit:return None
    # The short rail must physically reach this stem, without a filled gap.
    start=xs[0];connection=[]
    for x in range(min(round(sx),start),max(round(sx),start)+1):
        yy=sl*x+ic;lo=max(0,round(yy-.12*unit));hi=min(gray.shape[0],round(yy+.12*unit)+1);connection.append(bool(np.any(gray[lo:hi,x]<130)))
    if not all(connection):return None
    return {'accepted':True,'level':2,'mark':'backward hook'if side<0 else'forward hook','head_id':note['head_id'],'neighbor_head_id':neighbor['head_id'],'source_x_start':min(r[0]for r in selected),'source_x_end':max(r[0]for r in selected),'slope':sl,'intercept':ic,'thickness':float(np.median([r[2]for r in selected])),'length_spaces':length/unit,'actual_stem_contact_without_gap_fill':True,'unbeamed_gap_to_other_stem_spaces':(len(xs)-b)/unit,'full_primary_rail':primary,'actual_secondary_contact_stack':ss,'other_contact_stack':other,'reference_used':False}
