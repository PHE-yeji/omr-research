"""A continuous ink corridor above the actual staff can link tiny grace stems.

Blurred short beams may merge. This reader proves connectivity only; it does
not count beam levels or derive grace duration.
"""
import numpy as np

def read(gray,beam,unit,staff_lines):
    attacks=sorted(beam['attacks'],key=lambda a:a['stem_x'])
    x0,x1=[a['stem_x']for a in attacks]
    if not 1.25*unit<=x1-x0<=3.5*unit:return None
    xx=np.arange(round(x0+.12*unit),round(x1-.12*unit)+1)
    if len(xx)<.75*unit:return None
    samples=[]
    top=float(staff_lines[0]);staff_unit=float(np.median(np.diff(staff_lines)))
    for x in xx:
        predicted=beam['slope']*x+beam['intercept']
        # Staff-line ink cannot supply the link being proved.
        if predicted+.2*unit>=top-.3*staff_unit:return None
        ya,yb=round(predicted-.2*unit),round(predicted+.2*unit)+1
        if not 0<=ya<yb<=gray.shape[0]:return None
        hits=np.flatnonzero(gray[ya:yb,x]<130)
        if not len(hits):return None
        y=float(np.median(hits)+ya)
        samples.append((int(x),y,int(len(hits))))
    slope,intercept=map(float,np.polyfit([r[0]for r in samples],[r[1]for r in samples],1))
    if not .15<=abs(slope)<=.65:return None
    if max(abs(y-(slope*x+intercept))for x,y,_ in samples)>.2*unit:return None
    return {'actual_continuous_ink_samples':samples,'source_stem_contacts':[x0,x1],
        'fitted_ink_slope':slope,'fitted_ink_intercept':intercept,'actual_staff_lines':list(map(float,staff_lines)),
        'ink_stays_above_staff':True,'does_not_prove_beam_level_count':True,
        'grace_performance_duration_not_inferred':True,'reference_used':False}
