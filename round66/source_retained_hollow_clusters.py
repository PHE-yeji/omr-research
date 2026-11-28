"""Union nearby tall proposals only when one complete source chord owns all."""
import copy

import numpy as np

from octave_lines import staff_lines
from source_complete_hollow_reader import read
from source_owned_hollow_cluster import augment as old_augment


def groups(seg,u):
    eligible=[]
    for i,h in enumerate(seg['heads']):
        w,height=h['size']
        if h.get('hollow_cluster_proof') or not .4*u<w<2*u or not 1.2*u<height<6*u:continue
        x,y=h['center'];si=min(range(len(seg['staffs'])),key=lambda j:abs(np.mean(staff_lines(seg['staffs'][j],x))-y))
        eligible.append((i,h,si))
    remaining=set(range(len(eligible)));out=[]
    while remaining:
        connected={min(remaining)}
        while True:
            enlarged=set(connected)
            for j in remaining-connected:
                _,b,sb=eligible[j]
                for k in connected:
                    _,a,sa=eligible[k]
                    gap=abs(a['center'][1]-b['center'][1])-(a['size'][1]+b['size'][1])/2
                    if sa==sb and abs(a['center'][0]-b['center'][0])<.6*u and gap<1.5*u:
                        enlarged.add(j);break
            if enlarged==connected:break
            connected=enlarged
        remaining-=connected
        if not 2<=len(connected)<=6:continue
        members=[eligible[k]for k in sorted(connected)];boxes=[[h['center'][0]-h['size'][0]/2,h['center'][1]-h['size'][1]/2,h['center'][0]+h['size'][0]/2,h['center'][1]+h['size'][1]/2]for i,h,si in members]
        left,top=min(b[0]for b in boxes),min(b[1]for b in boxes);right,bottom=max(b[2]for b in boxes),max(b[3]for b in boxes)
        out.append({'original_ids':[m[0]for m in members],'original_heads':[m[1]for m in members],'staff_index':members[0][2],'union_blob':{'center':[(left+right)/2,(top+bottom)/2],'size':[right-left,bottom-top]}})
    return out


def candidate_points(seg,u):
    return [g['union_blob']['center']for g in groups(seg,u)]


def augment(gray,seg,u):
    out=old_augment(gray,seg,u);consumed=set();added=[];accepted=[];unresolved=[]
    for group in groups(seg,u):
        proof=read(gray,group['union_blob'],seg['staffs'][group['staff_index']],u)
        if not proof['accepted']:
            unresolved.append({**group,'reason':proof['reason']});continue
        assignments=[]
        for body in proof['bodies']:
            x,y=body['head']['center']
            owners=[i for i,h in zip(group['original_ids'],group['original_heads'])if abs(x-h['center'][0])<=h['size'][0]/2+.2*u and abs(y-h['center'][1])<=h['size'][1]/2+.2*u]
            assignments.append(owners)
        if any(len(a)!=1 for a in assignments)or set(a[0]for a in assignments)!=set(group['original_ids']):
            unresolved.append({**group,'reason':'complete_original_proposal_body_partition_not_unique','body_proposal_options':assignments});continue
        if any(np.hypot(*(np.array(b['head']['center'])-h['center']))<.5*u for b in proof['bodies']for i,h in enumerate(out['heads'])if i not in group['original_ids']):
            unresolved.append({**group,'reason':'union_body_collides_with_other_existing_head'});continue
        consumed.update(group['original_ids'])
        for j,(body,owners)in enumerate(zip(proof['bodies'],assignments)):
            added.append({**body['head'],'source':'complete_retained_hollow_union','original_retained_proposal_ids':group['original_ids'],'original_body_proposal_id':owners[0],'hollow_cluster_body_index':j,'hollow_cluster_staff_index':group['staff_index'],'hollow_cluster_proof':body})
        accepted.append({**group,'proof':proof,'body_proposal_assignments':assignments})
    out['heads']=[h for i,h in enumerate(out['heads'])if i not in consumed]+added
    out['retained_hollow_union']={'accepted':accepted,'unresolved':unresolved,'reference_used':False}
    # An unresolved original region is a coverage veto, never silently absent.
    for group in unresolved:out['hollow_cluster_recovery']['unresolved_removed_regions'].append({'old_id':group['original_ids'],'staff_index':group['staff_index'],'head':group['union_blob'],'reason':group['reason'],'retained_source_union':True})
    return out
