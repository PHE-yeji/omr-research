"""Refine out-of-staff pitch using actual nearby ledger strokes.

Staff-only extrapolation can drift by one diatonic step. Detect short,
horizontal ink below/above the head, assign ledger levels from staff geometry,
and fit their measured positions. No melody shape, expected pitch or score
identity enters this calculation. Ambiguous evidence is reported explicitly.
"""
import numpy as np
from octave_lines import staff_lines
from repair_octave import written_index
from beam_graph import runs


def read(head,staff,clef,gray):
    old=written_index(head,staff,clef,gray)
    if old is None:return None
    x,y=head['center'];ys=staff_lines(staff,x);unit=(ys[-1]-ys[0])/4
    side=-1 if y<ys[0]-.65*unit else 1 if y>ys[-1]+.65*unit else 0
    evidence={'method':'staff_lattice','original_index':old[0],'original_residual':old[1],
              'ledger_strokes':[],'reference_used':False}
    if not side:return {'index':old[0],'residual':old[1],'raw_index':old[2],'evidence':evidence}
    boundary=ys[0]if side<0 else ys[-1]
    # Re-read the actual boundary line in the same scan; segmented geometry
    # supplies its search neighbourhood, not its final pixel location.
    xa=max(0,round(x-5*unit));xb=min(gray.shape[1],round(x+5*unit))
    ya=max(0,round(boundary-.4*unit));yb=min(gray.shape[0],round(boundary+.4*unit)+1)
    projection=np.sum(gray[ya:yb,xa:xb]<130,axis=1)
    if not projection.size:return {'index':old[0],'residual':old[1],'raw_index':old[2],'evidence':evidence}
    peaks=np.flatnonzero(projection>=projection.max()*.85)
    if peaks.size:boundary=float(ya+np.mean(peaks))
    lo=max(0,round(min(boundary,y)-.15*unit));hi=min(gray.shape[0],round(max(boundary,y)+.15*unit)+1)
    xa=max(0,round(x-.65*unit));xb=min(gray.shape[1],round(x+.65*unit))
    if hi<=lo or xb<=xa:return {'index':old[0],'residual':old[1],'raw_index':old[2],'evidence':evidence}
    profile=np.mean(gray[lo:hi,xa:xb]<130,axis=1)
    candidates=[]
    for a,b in runs(profile>=.6):
        cy=lo+(a+b-1)/2;distance=(cy-boundary)*side;level=round(distance/unit)
        if not 1<=level<=20 or b-a>.35*unit:continue
        if (y-cy)*side<.35*unit:continue  # never use the target head as a ledger
        if abs(distance/unit-level)>.45:continue
        candidates.append({'y':cy,'distance':distance,'level':level,'thickness':b-a,
                           'horizontal_ink_support':float(profile[a:b].mean())})
    # Distinct actual ledger lines; do not let two fragments of one printed
    # level count as independent anchors.
    unique={}
    for c in candidates:
        if c['level']not in unique or c['horizontal_ink_support']>unique[c['level']]['horizontal_ink_support']:
            unique[c['level']]=c
    candidates=sorted(unique.values(),key=lambda c:c['level']);evidence['ledger_strokes']=candidates
    if not candidates:return {'index':old[0],'residual':old[1],'raw_index':old[2],'evidence':evidence}
    if len(candidates)>=2:
        step,intercept=np.polyfit([c['level']for c in candidates],[c['distance']for c in candidates],1)
    else:step=candidates[0]['distance']/candidates[0]['level'];intercept=0.
    fit_error=max(abs(c['distance']-(step*c['level']+intercept))for c in candidates)
    if not .7*unit<step<1.3*unit or abs(intercept)>.6*unit or fit_error>.16*unit:
        evidence['rejected_fit']=True
        return {'index':old[0],'residual':old[1],'raw_index':old[2],'evidence':evidence}
    sign,line,octave=clef
    ref={'G':4*7+4,'F':3*7+3,'C':4*7}[sign]-2*(line-1)+7*octave
    boundary_index=ref+(8 if side<0 else 0)
    raw=boundary_index-side*2*((y-boundary)*side-intercept)/step
    value=round(raw);residual=abs(raw-value)
    # Worn scans can shift the two visible short ledgers by several pixels.
    # Extrapolating their unconstrained slope then moves a more distant head
    # by a diatonic step. Anchor at the nearest actual ledger and use the
    # independently printed five staff lines as the spacing ruler instead.
    # Apply only to short ledger ladders whose fitted scale materially
    # differs from that ruler; high-register established fits stay intact.
    if len(candidates)<=2 and abs(step/unit-1)>.09:
        yy=[]
        for staff_y in ys:
            a=max(0,round(staff_y-.4*unit));b=min(gray.shape[0],round(staff_y+.4*unit)+1)
            xa=max(0,round(x-5*unit));xb=min(gray.shape[1],round(x+5*unit))
            pp=np.sum(gray[a:b,xa:xb]<110,axis=1)
            if not pp.size or pp.max()<2*unit:break
            hits=np.flatnonzero(pp>=pp.max()*.85);yy.append(float(a+hits.mean()))
        if len(yy)==5:
            ruler,origin=np.polyfit(np.arange(5),yy,1)
            error=max(abs(v-(ruler*i+origin))for i,v in enumerate(yy))
            if .9*unit<ruler<1.1*unit and error<.15*unit:
                anchor=min(candidates,key=lambda c:abs(y-c['y']))
                local_raw=boundary_index-side*2*anchor['level']-side*2*((y-anchor['y'])*side)/ruler
                local_index=round(local_raw);local_residual=abs(local_raw-local_index)
                evidence['nearest_ledger_staff_ruler']={'actual_staff_lines':yy,'staff_fit_error':float(error),
                    'staff_unit':float(ruler),'anchor':anchor,'proposed_index':local_index,
                    'proposed_residual':float(local_residual),'actual_source_pixels':True}
                if local_residual<.32:
                    evidence['method']='nearest_actual_ledger_with_five_line_ruler'
                    return {'index':local_index,'residual':float(local_residual),'raw_index':float(local_raw),'evidence':evidence}
    evidence.update(method='measured_ledger_strokes',measured_unit=float(step),
                    boundary_y=boundary,fit_intercept=float(intercept),fit_error=float(fit_error),
                    proposed_index=value,proposed_residual=float(residual),anchors=len(candidates))
    # A single ledger plus the boundary is useful for subpixel refinement, but
    # does not on its own justify changing a previously decoded diatonic step.
    if value!=old[0]and(len(candidates)<2 or residual>.32):
        evidence['requires_review']=True
        return {'index':old[0],'residual':old[1],'raw_index':old[2],'evidence':evidence}
    return {'index':value,'residual':float(residual),'raw_index':float(raw),'evidence':evidence}
