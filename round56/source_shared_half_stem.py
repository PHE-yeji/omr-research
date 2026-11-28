"""Bind a short hollow chord member to a longer, same actual connected stem."""
import numpy as np
from source_backbone_values import stem
from source_competing_staff_shapes import read as shapes
from source_shared_clock import source_dots
def read(gray,row,physical,u):
    h=row['head'];si=row['staff_index'];shape=row['shape_proof'];head={'center':shape['center'],'size':shape['size']};x,y=head['center'];dots=source_dots(gray,h,u);proofs=[]
    if shape['kind']!='half'or dots is None:return []
    for peer in physical:
        if peer['id']==row['id']or peer['staff_index']!=si or peer.get('split_body'):continue
        ph=peer['head'];px,py=ph['center']
        if abs(px-x)>.6*u or not .45*u<abs(py-y)<5*u:continue
        fits=[p for p in shapes(gray,ph,row['physical_staff'],u)if p['accepted']and p['kind']=='half'and np.hypot(*(np.array(p['center'])-ph['center']))<.35*u]
        if len(fits)!=1 or source_dots(gray,ph,u)!=dots:
            # Actual dot coordinates differ by pitch; count must agree.
            dd=source_dots(gray,ph,u)
            if len(fits)!=1 or dd is None or len(dd)!=len(dots):continue
        fit=fits[0];fitted={'center':fit['center'],'size':fit['size']};ss=[s for up in [True,False]if(s:=stem(gray,fitted,u,up))is not None]
        if len(ss)!=1:continue
        s=ss[0];up=s['direction']=='up';expected=x+(1 if up else-1)*head['size'][0]/2
        if abs(s['x']-expected)>.25*u:continue
        if (up and not s['free_y']<y<py)or(not up and not py<y<s['free_y']):continue
        lo,hi=sorted([py,y]);support=[]
        for yy in range(round(lo),round(hi)+1):support.append(bool(np.any(gray[yy,round(s['x'])-1:round(s['x'])+2]<140)))
        if not support or np.mean(support)<.98:continue
        proofs.append({**s,'head_y':y,'length_spaces':abs(s['free_y']-y)/u,'shared_hollow_chord_stem_proof':{'peer_id':peer['id'],'peer_head':ph,'peer_positive_hollow_shape':fit,'peer_actual_long_stem':s,'actual_connecting_column_support':float(np.mean(support)),'same_dot_count':len(dots),'reference_used':False}})
    unique={(p['direction'],p['x'],p['free_y']):p for p in proofs};return list(unique.values())if len(unique)==1 else []
