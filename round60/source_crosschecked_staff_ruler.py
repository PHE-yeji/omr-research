"""Measure five source lines across two domains and independent line holdouts.

Every line is checked against a fit of the other four. A near-parallel slur
cannot drag its own least-squares ruler into acceptance. Thin actual support
must survive both observation domains; source pixels are never modified.
"""
import itertools
import cv2,numpy as np
from octave_lines import staff_lines

def window(gray,head,staff,u,width):
    x,y=head['center'];lx,rx=max(0,round(x-width*u)),min(gray.shape[1],round(x+width*u));candidates=[]
    for sy in staff_lines(staff,x):
        ya,yb=max(0,round(sy-.4*u)),min(gray.shape[0],round(sy+.4*u)+1);p=np.sum(gray[ya:yb,lx:rx]<140,axis=1)
        if not len(p)or p.max()<6*u:return []
        runs=[]
        for yy in np.flatnonzero(p>=.85*p.max()):
            if not runs or yy>runs[-1][-1]+1:runs.append([])
            runs[-1].append(int(yy))
        rr=[{'kind':'actual_long_staff_stroke','y':ya+float(np.mean(r)),'long_support_pixels':int(max(p[j]for j in r)),
             'thin_run_pixels':len(r),'source_x_bounds':[lx,rx],'observation_half_width_spaces':width}
            for r in runs if r[-1]-r[0]<=.3*u]
        if not rr or len(rr)>4:return []
        candidates.append(rr)
    solutions=[]
    for proof in itertools.product(*candidates):
        values=[p['y']for p in proof];step,origin=np.polyfit(np.arange(5),values,1);error=max(abs(v-(origin+j*step))for j,v in enumerate(values))
        if not .9*u<step<1.1*u or error>.15*u:continue
        checks=[]
        for omitted in range(5):
            train=[j for j in range(5)if j!=omitted];ss,oo=np.polyfit(train,[values[j]for j in train],1);predicted=float(ss*omitted+oo)
            checks.append({'line_index':omitted,'predicted_from_other_four':predicted,'actual_y':values[omitted],'error_pixels':abs(predicted-values[omitted])})
        if any(q['error_pixels']>.15*u for q in checks):continue
        solutions.append({'lines':values,'proofs':list(proof),'ruler_unit':float(step),'global_fit_max_error':float(error),
                          'independent_line_checks':checks,'source_pixels_not_modified':True})
    return solutions

def measured_lines(gray,head,staff,u):
    domains=[window(gray,head,staff,u,width)for width in [8,12]]
    if any(len(s)!=1 for s in domains):return None
    a,b=[s[0]for s in domains]
    if any(abs(v-w)>.1*u for v,w in zip(a['lines'],b['lines'])):return None
    actual=list(a['lines']);proofs=list(a['proofs']);step=a['ruler_unit'];x,y=head['center']
    result={'lines':actual,'proofs':proofs,'ruler_unit':step,'two_domain_ruler_agreement':domains,
            'each_line_predicted_without_its_own_ink':True,'source_pixels_not_modified':True}
    if y<actual[0]-.65*u:side=-1;boundary=actual[0]
    elif y>actual[-1]+.65*u:side=1;boundary=actual[-1]
    else:return result
    # Same positive complete lattice-ledger evidence as the old reader.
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
    return result
