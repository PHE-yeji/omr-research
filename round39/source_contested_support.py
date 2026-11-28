"""Narrow source-only ownership conflict proof, never delete on nonassignment alone."""
import copy
from fractions import Fraction as F
import cv2,numpy as np
from source_assignment import assign as original_assign
from source_shared_clock import physical_roles,source_dots
from source_backbone_values import stem
from source_clock import head_ink
from sloped_stacks import read as stack
from octave_lines import staff_lines
from ledger_pitch import read as ledger
from source_flag_values import read as original_flag
from source_flag_anchored import read as anchored_flag

def detached_quarter(gray,head,staff,u):
    """A remote tie/head cannot act as a flag attached to a free stem end.

    No ink is erased in the source. Both sides are inspected; connected
    components that approach the stem origin veto a bare-quarter reading.
    """
    if not head_ink(gray,{'head':head},u)['accepted']:return None
    ss=[s for up in [True,False] if(s:=stem(gray,head,u,up))is not None]
    if len(ss)!=1:return None
    s=ss[0];x,fy,hy=s['x'],s['free_y'],s['head_y'];up=s['direction']=='up'
    for reader in [original_flag,anchored_flag]:
        f=reader(gray,head,staff,u,up)
        if f and f['accepted']:return None
    strokes=stack(gray,x,fy,0,u)
    if strokes['count']:return None
    xa,xb=round(x-2*u),round(x+2*u)
    ya,yb=(round(fy-.35*u),round(min(fy+3.3*u,hy-.5*u)))if up else(round(max(fy-3.3*u,hy+.5*u)),round(fy+.35*u))
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]or yb<=ya:return None
    ink=(gray[ya:yb,xa:xb]<140).astype('uint8')
    for col in range(ink.shape[1]):
        for yy in staff_lines(staff,xa+col):ink[max(0,round(yy-.12*u)-ya):min(len(ink),round(yy+.12*u)+1-ya),col]=0
    ink[:,max(0,round(x-.23*u)-xa):min(ink.shape[1],round(x+.23*u)-xa+1)]=0
    _,labels,boxes,_=cv2.connectedComponentsWithStats(ink);remote=[]
    for i,(xx,yy,w,h,area)in enumerate(boxes[1:],1):
        if area<max(2,.04*u*u):continue
        sy,sx=np.where(labels==i);distance=float(np.hypot(sx+xa-x,sy+ya-fy).min()/u)
        if distance<.7:return None
        remote.append({'box':[int(xa+xx),int(ya+yy),int(w),int(h)],'area':int(area),'nearest_free_origin_spaces':distance})
    dots=source_dots(gray,head,u)
    if dots is None:return None
    return {'type':'quarter','dots':len(dots),'up':up,'stem':s,'beam_level':0,'value_proof':{'actual_source_pixels':True,'single_physical_stem':True,'zero_rail_stack':strokes,'free_end_exclusion_box':[xa,ya,xb-xa,yb-ya],'remote_unattached_components':remote,'both_sides_inspected':True,'no_source_ink_modified':True,'reference_used':False}}

def roles(gray,head,staff,u):
    ordinary=physical_roles(gray,head,staff,u)
    if len(ordinary)==1 and ordinary[0].get('flag'):
        r=ordinary[0];flag=r['flag']
        if not flag['accepted']or {1:'eighth',2:'16th',3:'32nd',4:'64th'}[flag['level']]!=r['type']:return []
        # The existing reader uses beam_level=0 for flags. A flag's source
        # written subdivision still belongs to the corresponding fast stream.
        return [{**r,'beam_level':flag['level']}]
    if ordinary:return ordinary
    bare=detached_quarter(gray,head,staff,u)
    return [bare]if bare else []

def expected(n):return(n['node'].findtext('type'),len(n['node'].findall('dot')))

def resolve_contested(notes,seg,spans,gray,staves_per_system,part_offsets,position):
    assigned,contexts=original_assign(notes,seg,spans,gray,staves_per_system,part_offsets,position)
    assigned=copy.deepcopy(assigned);proofs=[];claimed=set();cache={}
    def physical(hi,si,u):
        key=(hi,si)
        if key not in cache:cache[key]=roles(gray,seg['heads'][hi],seg['staffs'][si],u)
        return cache[key]
    identity=lambda n:tuple(n[k]for k in ['part','measure','staff','step','alter','octave','onset'])
    for ui,n in enumerate(notes):
        if ui in assigned or n['grace']or n['node'].find('time-modification')is not None:continue
        ctx=contexts.get(ui)
        if ctx is None:continue
        si,u=ctx['staff_index'],ctx['unit'];point=n['token'].get('image_coordinates')
        if point is None:continue
        candidates=[]
        for hi,h in enumerate(seg['heads']):
            hx,hy=h['center']
            if abs(hx-point[0])>5*u or abs(hy-point[1])>6*u:continue
            geo=ledger(h,seg['staffs'][si],n['clef'],gray)
            if geo is None or geo['residual']>.3 or geo['index']!=n['octave']*7+'CDEFGAB'.index(n['step']):continue
            vv=physical(hi,si,u)
            if len(vv)==1 and expected(n)==(vv[0]['type'],vv[0]['dots']):candidates.append((hi,vv[0]))
        if len(candidates)!=1:continue
        hi,v=candidates[0];owners=[i for i,a in assigned.items()if a['head_id']==hi]
        if len(owners)!=1:continue
        wi=owners[0];wrong=notes[wi];a=assigned[wi]
        if wi in claimed or ui in claimed or a['assignment_ambiguous']or a.get('reading_order_conflict'):continue
        if identity(n)!=identity(wrong)or expected(wrong)==expected(n):continue
        if wrong['grace']or wrong['node'].find('time-modification')is not None:continue
        # Do not discard an independently engraved second stem or annotations.
        stems=[s for up in [True,False]if(s:=stem(gray,seg['heads'][hi],u,up))is not None]
        if len(stems)!=1:continue
        if any(c.tag not in {'chord','pitch','duration','voice','type','dot','stem','staff','beam','notations'}for c in wrong['node'])or any(len(c)for c in wrong['node'].findall('notations')):continue
        # No second model pitch of this role may claim an untested alternative
        # source head in the same broad source neighborhood.
        alternative=[];unknown=[]
        wp=wrong['token'].get('image_coordinates')
        if wp is None:continue
        for hj,h in enumerate(seg['heads']):
            hx,hy=h['center']
            if abs(hx-wp[0])>5*u or abs(hy-wp[1])>6*u:continue
            geo=ledger(h,seg['staffs'][si],wrong['clef'],gray)
            if geo is None or geo['residual']>.3 or geo['index']!=wrong['octave']*7+'CDEFGAB'.index(wrong['step']):continue
            vv=physical(hj,si,u)
            if not vv:unknown.append(hj)
            if any((r['type'],r['dots'])==expected(wrong)for r in vv):alternative.append(hj)
        if alternative or unknown:continue
        assigned[ui]={**a,'typed_ownership_transfer':True,'original_wrong_owner':wi}
        del assigned[wi];claimed|={ui,wi}
        proofs.append({'retained_ordinal':ui,'removed_ordinal':wi,'head_id':hi,'staff_index':si,'physical_role':v,'sole_actual_stem':stems[0],'matching_retained_type':expected(n),'unsupported_extra_type':expected(wrong),'alternative_matching_heads':alternative,'unread_alternative_heads':unknown,'same_pitch_staff_onset':True,'removed_role_has_no_protected_annotations':True})
    return assigned,{'contexts':contexts,'contests':proofs,'rejected_extra_ordinals':[p['removed_ordinal']for p in proofs]}
