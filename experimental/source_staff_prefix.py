"""Prove a truncated straight staff prefix using all five long source lines."""
import numpy as np

def read(gray,start,target,ys,unit):
    if len(ys)!=5 or start-target<2*unit or target<0:return None
    xa,xb=round(target+.5*unit),round(start-.5*unit)
    if xb-xa<unit:return None
    proofs=[];actual=[]
    for sy in ys:
        ya,yb=max(0,round(sy-.6*unit)),min(gray.shape[0],round(sy+.6*unit)+1)
        projection=np.mean(gray[ya:yb,xa:xb]<140,axis=1);best=float(projection.max());hits=np.flatnonzero(projection>=max(.85,best-.015))
        if best<.9 or not len(hits)or hits[-1]-hits[0]>.3*unit:return None
        y=ya+float(hits.mean());step=max(1,round(2*unit));windows=[]
        for left in range(xa,xb,step):
            right=min(xb,left+step);patch=gray[max(0,round(y-.08*unit)):min(gray.shape[0],round(y+.08*unit)+1),left:right];support=float(np.mean(np.any(patch<140,axis=0)));windows.append(support)
        if not windows or min(windows)<.85:return None
        actual.append(y);proofs.append({'predicted_y':float(sy),'actual_y':y,'long_row_ink_support':best,'minimum_local_line_support':min(windows),'local_windows':len(windows)})
    gaps=np.diff(actual)
    if min(gaps)<.75*unit or max(gaps)>1.25*unit:return None
    return {'accepted':True,'source_box':[xa,max(0,round(actual[0]-unit)),xb-xa,round(actual[-1]-actual[0]+2*unit)],'actual_lines':actual,'line_proofs':proofs,'all_five_source_lines_required':True,'reference_used':False,'source_image_not_modified':True}
