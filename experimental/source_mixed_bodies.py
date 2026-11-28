"""Split two positive hollow/filled bodies with independently connected stems."""
import numpy as np
from source_competing_staff_shapes import read as shapes
from source_extended_stem import stem

def read(gray,blob,staff,u):
    w,h=blob['size']
    if not(.5*u<w<1.9*u and 1.2*u<h<3*u or 1.7*u<w<3.5*u and .5*u<h<1.4*u):return None
    fits=shapes(gray,blob,staff,u)
    if len(fits)!=2 or not all(f['accepted']for f in fits):return None
    half,filled=fits;dx=abs(half['center'][0]-filled['center'][0]);dy=abs(half['center'][1]-filled['center'][1])
    vertical=dx<.7*u and .65*u<dy<1.6*u
    horizontal=.9*u<dx<2.2*u and dy<.3*u
    if not(vertical or horizontal):return None
    if horizontal and dx<(half['size'][0]+filled['size'][0])/2-.2*u:return None
    bodies=[]
    for f in fits:
        head={'center':f['center'],'size':f['size']};ss=[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None]
        if len(ss)!=1:return None
        bodies.append({**f,'head':head,'actual_stems':ss})
    a,b=[q['actual_stems'][0]for q in bodies]
    if vertical and a['direction']==b['direction']:return None
    if abs(a['x']-b['x'])<.6*u:return None
    return {'accepted':True,'kind':'vertical_hollow_filled'if vertical else'adjacent_same_pitch_hollow_filled','bodies':bodies,'each_body_positive_and_each_actual_stem_unique':True,'same_pitch_column':bool(horizontal),'reference_used':False}
