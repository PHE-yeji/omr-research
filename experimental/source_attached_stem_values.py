"""Preserve every actual filled-head stem role; trace whole physical rails."""
import itertools
from source_backbone_values import read as typed_value
from source_extended_stem import stem
from source_shared_clock import source_dots
from source_component_flags import read as flag
from sloped_stacks import read as stack
from source_attached_rail_stacks import read as continuous
from source_continuous_stacks import fit_rail
from sloped_stacks import read as sloped_stack
from beam_graph import runs
import cv2,numpy as np

def short_continuous(gray,beam,u):
    aa=sorted(beam['attacks'],key=lambda a:a['stem_x']);xs=[a['stem_x']for a in aa];x1,x2=xs[0],xs[-1]
    if not 1.5*u<x2-x1<2*u:return None
    ink=(gray<130).astype(np.uint8)*255;p=fit_rail(ink,x1,x2,beam['slope'],beam['intercept'],xs,u)
    if p is None or p['sample_support']<.9:return None
    counts=[sloped_stack(gray,x,p['slope']*x+p['intercept'],p['slope'],u)for x in xs]
    if any(r['count']!=1 for r in counts):return None
    contacts=[]
    for a in aa:
        for h in a['heads']:
            x=h['stem_x'];by=p['slope']*x+p['intercept'];hy=h['head_center'][1];yy=np.arange(round(min(hy,by)),round(max(hy,by))+1);path=np.any(gray[yy,round(x)-1:round(x)+2]<160,axis=1);support=float(path.mean())
            if support<.985 or max([b-a for a,b in runs(~path)]or[0])>.12*u:return None
            contacts.append({'head_id':h['head_id'],'stem_x':x,'source_path_support':support})
    return {'count':1,'actual_rails':[p],'actual_contacts':contacts,'short_single_rail_all_actual_contacts':True,'actual_contact_stacks':counts,'reference_used':False}

TYPES={1:'eighth',2:'16th',3:'32nd',4:'64th'}
def read(gray,head,staff,u):
    ss=[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None];dots=source_dots(gray,head,u)
    if not ss or dots is None:return []
    roles=[]
    for s in ss:
        up=s['direction']=='up';v=None
        fp=flag(gray,head,staff,u,up)
        if fp and fp['accepted']:v={'type':TYPES[fp['level']],'dots':len(dots),'stem':s,'up':up,'beam_level':fp['level'],'flag':fp}
        for kind in ['quarter','eighth','16th','32nd','64th']:
            if v is not None:break
            p=typed_value(gray,head,staff,u,up,kind,len(dots))
            if p:
                v={'type':kind,'dots':len(dots),'stem':s,'up':up,'beam_level':p['stack']['count'],'value_proof':p};break
        if v is None:
            fp=flag(gray,head,staff,u,up)
            if fp and fp['accepted']:v={'type':TYPES[fp['level']],'dots':len(dots),'stem':s,'up':up,'beam_level':fp['level'],'flag':fp}
        # Uncertain stem ends may only become timed roles with independently
        # proved continuous rails. No bare value is guessed from the meter.
        if v is None:v={'type':None,'dots':len(dots),'stem':s,'up':up,'beam_level':None,'requires_continuous_rail_proof':True}
        roles.append(v)
    return roles

def trace(gray,rows,u):
    links=[];counts={};attempts=[]
    rr=sorted([r for r in rows if r['shape_proof']['kind']=='filled'and not r['value'].get('flag')],key=lambda r:r['value']['stem']['x']);seen=set()
    for left,right in itertools.combinations(rr,2):
            x1,x2=left['value']['stem']['x'],right['value']['stem']['x']
            if not 1.5*u<x2-x1<24*u:continue
            slope=(right['value']['stem']['free_y']-left['value']['stem']['free_y'])/(x2-x1);intercept=left['value']['stem']['free_y']-slope*x1
            if abs(slope)>.5:continue
            group=[r for r in rr if x1<=r['value']['stem']['x']<=x2 and abs(r['value']['stem']['free_y']-(slope*r['value']['stem']['x']+intercept))<=.45*u];ids=tuple(r['id']for r in group)
            if ids in seen:continue
            seen.add(ids);stems=[r['value']['stem']for r in group]
            if any(not .7*u<b['x']-a['x']<8*u for a,b in zip(stems,stems[1:])):continue
            x1,x2=stems[0]['x'],stems[-1]['x'];slope=(stems[-1]['free_y']-stems[0]['free_y'])/(x2-x1);intercept=stems[0]['free_y']-slope*x1
            if abs(slope)>.5 or any(abs(s['free_y']-(slope*s['x']+intercept))>.45*u for s in stems):continue
            beam={'slope':slope,'intercept':intercept,'attacks':[{'stem_x':r['value']['stem']['x'],'heads':[{'head_id':r['id'],'head_center':r['head']['center'],'stem_x':r['value']['stem']['x'],'stem_direction':r['value']['stem']['direction']}]}for r in group]}
            p=continuous(gray,beam,u)if x2-x1>=2*u else short_continuous(gray,beam,u)
            if p is None or p['count']not in TYPES:continue
            ids=[r['id']for r in group]
            for hid in ids:counts.setdefault(hid,set()).add(p['count'])
            links.append({'source_role_ids':ids,'stack':p,'actual_rail':p['actual_rails'][0],'directions':[r['value']['stem']['direction']for r in group],'physical_staff_indices':[r['staff_index']for r in group],'all_actual_role_contacts_traced':True})
    issues=[]
    for r in rows:
        if r['shape_proof']['kind']!='filled':continue
        v=r['value'];levels=counts.get(r['id'],set())
        if len(levels)>1:issues.append({'head':r['id'],'reason':'competing_continuous_rail_levels'});continue
        if levels:
            level=next(iter(levels));r['value']={**v,'type':TYPES[level],'beam_level':level,'complete_source_rail_role_proof':True}
        elif v['type']is None or v['beam_level']and not v.get('flag'):issues.append({'head':r['id'],'reason':'complete_actual_rail_or_value_unproved'})
    return links,issues
