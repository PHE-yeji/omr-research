"""Refine an inner-hole segmentation seed from a complete source glyph fit."""
import copy,hashlib
import numpy as np
from source_mixed_lobes import fit
from source_shared_clock import open_value
from octave_lines import staff_lines
def refine(gray,seg,u):
    out=copy.deepcopy(seg);proofs=[]
    for hid,h in enumerate(seg['heads']):
        w,hh=h['size'];x,y=h['center']
        if not .25*u<w<.7*u or not .25*u<hh<.7*u:continue
        vp=open_value(gray,h,u)
        if vp is None:continue
        si=min(range(len(seg['staffs'])),key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));matches=fit(gray,h,seg['staffs'][si],u);accepted=[r for r in matches if r['kind']=='half'and r['accepted']]
        if len(accepted)!=1:continue
        r=accepted[0]
        if np.hypot(*(np.array(r['center'])-h['center']))>.5*u:continue
        new={**h,'center':r['center'],'size':r['size'],'source':'complete_hollow_glyph_from_inner_seed'};value=open_value(gray,new,u)
        if value is None:continue
        if any(j!=hid and np.hypot(*(np.array(q['center'])-new['center']))<.55*u for j,q in enumerate(seg['heads'])):continue
        out['heads'][hid]=new;proofs.append({'head_id':hid,'old_head':h,'new_head':new,'complete_glyph_fit':r,'new_value':value,'reference_used':False})
    out['hollow_seed_refinements']=proofs;out['hollow_source_pixels_sha256']=hashlib.sha256(gray.tobytes()).hexdigest();return out
