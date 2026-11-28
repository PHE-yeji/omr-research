"""Validate small heads' shorter stems without the normal-size stem cap."""
import cv2,numpy as np
from sloped_stacks import refine
from source_clock import head_ink

def read(gray,beam,decoded,segmentation,unit):
    rails=refine(gray,beam,unit)
    if rails is None:return None
    ids=[hi for a in beam['attacks']for hi in a['head_ids']]
    if len(ids)!=beam['attack_count']or len(set(ids))!=len(ids)or any(hi not in decoded for hi in ids):return None
    proofs=[]
    for a in beam['attacks']:
        hi=a['head_ids'][0];h=decoded[hi][1];shape=segmentation['heads'][hi];head=head_ink(gray,{'head':shape},unit)
        if not head['accepted']or h['geometry_residual']>.35:return None
        x=a['stem_x'];hy=h['center'][1]
        # The closest actual rail is the inner endpoint of the bare stem.
        rail=min(rails['actual_rails'],key=lambda r:abs(r['slope']*x+r['intercept']-hy));by=rail['slope']*x+rail['intercept']
        if abs(hy-by)<.8*unit:return None
        lower,upper=sorted([hy,by]);ya=round(lower+.2*unit);yb=round(upper-.2*unit);xx=round(x)
        path=np.any(gray[max(0,ya):min(gray.shape[0],yb),max(0,xx-2):min(gray.shape[1],xx+3)]<170,axis=1)
        if len(path)<.5*unit or np.mean(path)<.88:return None
        proofs.append({'head_id':hi,'source_head':head,'short_actual_stem_length_spaces':abs(hy-by)/unit,'bare_stem_core_support':float(np.mean(path))})
    return {'head_ids':ids,'actual_parallel_rails':rails,'heads':proofs,'basis':'actual_small_head_short_stem_and_independently_traced_rails','reference_used':False}
