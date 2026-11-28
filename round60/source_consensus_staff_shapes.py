"""Compete hollow/filled heads after positively measured staff/ledger strokes.

Actual ledger ink can cross a hollow core. Only thin strokes on an independently
measured five-line ruler, with ink on both sides of the head, are masked in
both actual and candidate glyph evidence. Acceptance gates stay unchanged.
"""
import itertools,cv2,numpy as np
from octave_lines import staff_lines
from source_mixed_lobes import templates
from source_crosschecked_staff_ruler import measured_lines

def read(gray,head,staff,u):
    lines=measured_lines(gray,head,staff,u)
    if lines is None:return []
    x,y=head['center'];w,h=head['size'];bank=templates(round(u,1));mw=max(t['ink'].shape[1]for t in bank);mh=max(t['ink'].shape[0]for t in bank);xa,xb=max(0,round(x-.7*u)-mw),min(gray.shape[1],round(x+.7*u)+mw+1);ya,yb=max(0,round(y-.85*h)-mh),min(gray.shape[0],round(y+.85*h)+mh+1);actual=(gray[ya:yb,xa:xb]<140).astype('float32');mask=np.ones_like(actual)
    for sy in lines['lines']:
        lo,hi=max(0,round(sy-.12*u)-ya),min(mask.shape[0],round(sy+.12*u)+1-ya)
        if hi>lo:mask[lo:hi]=0
    observed=actual*mask;rows=[]
    for t in bank:
        a=t['ink'].astype('float32');hh,ww=a.shape
        if hh>observed.shape[0]or ww>observed.shape[1]:continue
        inter=cv2.matchTemplate(observed,a,cv2.TM_CCORR);expected=cv2.matchTemplate(mask,a,cv2.TM_CCORR);count=cv2.matchTemplate(observed,np.ones_like(a),cv2.TM_CCORR);visible=cv2.matchTemplate(mask,np.ones_like(a),cv2.TM_CCORR)/(hh*ww);scores=inter/np.maximum(1,expected+count-inter);cy,cx=np.indices(scores.shape);cy+=ya+hh//2;cx+=xa+ww//2;valid=(visible>=.55)&(abs(cx-x)<=.7*u)&(abs(cy-y)<=.85*h);yy,xx=np.where(valid)
        rows.extend({'kind':t['kind'],'font':t['font'],'center':[int(cx[py,px]),int(cy[py,px])],'size':[ww,hh],'iou':float(scores[py,px]),'expected_coverage':float(inter[py,px]/max(1,expected[py,px])),'observed_coverage':float(inter[py,px]/max(1,count[py,px])),'visible_fraction':float(visible[py,px])}for py,px in zip(yy,xx))
    result=[]
    for kind in['half','filled']:
        candidates=[r for r in rows if r['kind']==kind]
        if not candidates:return []
        best=max(candidates,key=lambda r:r['iou']);rival=max((r['iou']for r in rows if r['kind']!=kind and np.hypot(*(np.array(r['center'])-best['center']))<.25*u),default=0);margin=best['iou']-rival;result.append({**best,'kind_margin':margin,'accepted':best['iou']>.7 and margin>.12,'actual_line_proofs':lines,'generic_fonts_only':True,'reference_used':False})
    return result
