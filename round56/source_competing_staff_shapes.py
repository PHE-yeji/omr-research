"""Compete hollow/filled heads after positively measured staff/ledger strokes.

Actual ledger ink can cross a hollow core. Only thin strokes on an independently
measured five-line ruler, with ink on both sides of the head, are masked in
both actual and candidate glyph evidence. Acceptance gates stay unchanged.
"""
import itertools,cv2,numpy as np
from octave_lines import staff_lines
from source_mixed_lobes import templates
def measured_lines(gray,head,staff,u):
    x,y=head['center'];predicted=staff_lines(staff,x);lx,rx=max(0,round(x-5*u)),min(gray.shape[1],round(x+5*u));candidates=[]
    for sy in predicted:
        ya,yb=max(0,round(sy-.4*u)),min(gray.shape[0],round(sy+.4*u)+1);p=np.sum(gray[ya:yb,lx:rx]<140,axis=1)
        if not len(p)or p.max()<6*u:return None
        hits=np.flatnonzero(p>=.85*p.max());runs=[]
        for yy in hits:
            if not runs or yy>runs[-1][-1]+1:runs.append([])
            runs[-1].append(int(yy))
        rr=[{'kind':'actual_long_staff_stroke','y':ya+float(np.mean(run)),'long_support_pixels':int(max(p[j]for j in run)),'thin_run_pixels':len(run)}for run in runs if run[-1]-run[0]<=.3*u]
        if not rr or len(rr)>4:return None
        candidates.append(rr)
    solutions=[]
    for proof in itertools.product(*candidates):
        actual=[p['y']for p in proof];step,origin=np.polyfit(np.arange(5),actual,1);error=max(abs(v-(origin+j*step))for j,v in enumerate(actual))
        if not .9*u<step<1.1*u or error>.15*u:continue
        solutions.append((actual,list(proof),float(step),float(error)))
    if len(solutions)!=1:return None
    actual,proofs,step,error=solutions[0]
    if y<actual[0]-.65*u:side=-1;boundary=actual[0]
    elif y>actual[-1]+.65*u:side=1;boundary=actual[-1]
    else:return {'lines':actual,'proofs':proofs,'ruler_unit':float(step),'source_pixels_not_modified':True}
    for level in range(1,int(abs(y-boundary)/step)+2):
        sy=boundary+side*level*step
        if abs(sy-y)>1.3*u:continue
        ya,yb=max(0,round(sy-.25*u)),min(gray.shape[0],round(sy+.25*u)+1);xa,xb=max(0,round(x-u)),min(gray.shape[1],round(x+u)+1);p=np.mean(gray[ya:yb,xa:xb]<140,axis=1);best=float(p.max());hits=np.flatnonzero(p>=max(.75,best-.015))
        if not len(hits)or hits[-1]-hits[0]>.25*u:continue
        yy=ya+float(hits.mean());row=np.any(gray[ya+int(hits[0]):ya+int(hits[-1])+1,xa:xb]<140,axis=0);center=round(x)-xa
        if not 0<=center<len(row)or not row[center]:continue
        left=right=center
        while left>0 and row[left-1]:left-=1
        while right+1<len(row)and row[right+1]:right+=1
        wings=[(x-(xa+left))/u,((xa+right)-x)/u]
        if min(wings)<.65 or right-left<1.5*u:continue
        actual.append(yy);proofs.append({'kind':'actual_lattice_ledger_stroke','y':yy,'predicted_y':float(sy),'level':level,'side':side,'horizontal_ink_support':best,'left_right_continuous_stroke_spaces':wings,'actual_stroke_x_bounds':[xa+left,xa+right],'thin_unique_run_pixels':int(hits[-1]-hits[0]+1)})
    return {'lines':actual,'proofs':proofs,'ruler_unit':float(step),'source_pixels_not_modified':True}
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
