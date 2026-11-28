"""Split a tall filled-core proposal only with complete positive source ink."""
import copy

import cv2
import numpy as np

from source_consensus_staff_shapes import read as shapes
from source_extended_stem import stem
from source_crosschecked_staff_ruler import measured_lines
from source_mixed_lobes import templates
from octave_lines import staff_lines


def read(gray,blob,staff,u):
    x,y=blob['center'];w,h=blob['size'];fail=lambda reason,**extra:{'accepted':False,'reason':reason,'reference_used':False,**extra}
    if not .4*u<w<2*u or not 1.5*u<h<6*u:return fail('unsupported_tall_filled_proposal')
    ruler=measured_lines(gray,blob,staff,u)
    if ruler is None:return fail('independent_staff_ruler_unproved')
    unit=ruler['ruler_unit'];bottom=ruler['lines'][4];bodies=[];rivals=[]
    lo=int(np.floor((bottom-(y+h/2+.35*u))/(unit/2)));hi=int(np.ceil((bottom-(y-h/2-.35*u))/(unit/2)))
    for index in range(lo,hi+1):
        seed={'center':[x,bottom-index*unit/2],'size':[u,.8*u]}
        for shape in shapes(gray,seed,staff,u):
            if not shape['accepted']or np.hypot(*(np.array(shape['center'])-seed['center']))>.35*u:continue
            if shape['kind']!='filled':rivals.append(shape);continue
            if any(np.hypot(*(np.array(shape['center'])-q['shape']['center']))<.4*u for q in bodies):continue
            head={'center':shape['center'],'size':shape['size']};bodies.append({'head':head,'shape':shape,'direct_actual_stems':[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None]})
    if rivals:return fail('positive_hollow_rival_in_filled_cluster',rivals=rivals)
    if len(bodies)<2:return fail('multiple_positive_filled_bodies_not_proved',bodies=bodies)
    bodies.sort(key=lambda b:b['head']['center'][1]);xs=[b['head']['center'][0]for b in bodies];ys=[b['head']['center'][1]for b in bodies]
    if max(xs)-min(xs)>.5*u or any(not .45*u<b-a<1.7*u for a,b in zip(ys,ys[1:])):return fail('not_one_supported_filled_chord_column')
    if abs((ys[0]+ys[-1])/2-y)>.35*u or min(b['head']['center'][1]-b['head']['size'][1]/2 for b in bodies)>y-h/2+.15*u or max(b['head']['center'][1]+b['head']['size'][1]/2 for b in bodies)<y+h/2-.15*u:return fail('original_vertical_envelope_not_explained')
    groups=[]
    for body in bodies:
        for s in body['direct_actual_stems']:
            matches=[g for g in groups if g[0]['direction']==s['direction']and abs(g[0]['x']-s['x'])<.15*u and abs(g[0]['free_y']-s['free_y'])<.15*u]
            if matches:matches[0].append(s)
            else:groups.append([s])
    complete=[g for g in groups if len(g)==len(bodies)]
    if len(complete)!=1:return fail('unique_complete_actual_common_stem_not_proved',stem_groups=groups,bodies=bodies)
    groups=complete
    group=groups[0];up=group[0]['direction']=='up';sx=float(np.median([s['x']for s in group]));free=float(np.median([s['free_y']for s in group]));shared={'x':sx,'free_y':free,'direction':group[0]['direction']}
    if min(abs(free-b['head']['center'][1])for b in bodies)<=2.4*u:return fail('common_stem_outer_extension_too_short')
    for body in bodies:
        hx,hy=body['head']['center'];expected=hx+(1 if up else-1)*body['head']['size'][0]/2
        if abs(sx-expected)>.25*u or(up and not free<hy)or(not up and not free>hy):return fail('body_not_attached_to_same_actual_stem')
        yy=np.arange(round(min(hy,free)),round(max(hy,free))+1);support=float(np.any(gray[yy,round(sx)-1:round(sx)+2]<140,axis=1).mean())
        if support<.985:return fail('actual_common_stem_path_not_continuous')
        body['actual_common_stem']={**shared,'head_y':hy,'length_spaces':abs(hy-free)/u,'actual_path_support':support}
    left=round(min(b['head']['center'][0]-b['head']['size'][0]/2 for b in bodies)-.15*u);right=round(max(b['head']['center'][0]+b['head']['size'][0]/2 for b in bodies)+.15*u)+1;top=round(min(y-h/2,min(b['head']['center'][1]-b['head']['size'][1]/2 for b in bodies))-.15*u);bottom=round(max(y+h/2,max(b['head']['center'][1]+b['head']['size'][1]/2 for b in bodies))+.15*u)+1
    if min(left,top)<0 or right>gray.shape[1]or bottom>gray.shape[0]:return fail('filled_cluster_claim_touches_boundary')
    owned=np.zeros((bottom-top,right-left),np.uint8);strokes=np.zeros_like(owned)
    for body in bodies:
        shape=body['shape'];t=next(t['ink']for t in templates(round(u,1))if t['kind']=='filled'and t['font']==shape['font']);hh,ww=t.shape;hx,hy=shape['center'];lx,ty=hx-ww//2,hy-hh//2
        for py,px in zip(*np.where(t)):
            yy,xx=ty+int(py)-top,lx+int(px)-left
            if 0<=yy<owned.shape[0]and 0<=xx<owned.shape[1]:owned[yy,xx]=1
        for line in shape['actual_line_proofs']['proofs']:
            yy=round(line['y'])-top;r=max(1,int(np.ceil(line.get('thin_run_pixels',line.get('thin_unique_run_pixels',1))/2)));a,b=max(0,yy-r),min(owned.shape[0],yy+r+1)
            if b>a:strokes[a:b]=1
    owned=cv2.dilate(owned,np.ones((3,3),np.uint8));owned|=strokes;a,b=max(0,round(sx-.15*u)-left),min(owned.shape[1],round(sx+.15*u)-left+1);owned[:,a:b]=1
    actual=(gray[top:bottom,left:right]<140).astype('uint8');residual=actual*(1-owned);_,_,stats,_=cv2.connectedComponentsWithStats(residual);unowned=[list(map(int,b))for b in stats[1:]if b[4]>.025*u*u or b[3]>.2*u or b[2]>.6*u]
    if unowned:return fail('unowned_actual_ink_in_filled_claim',audit_box=[left,top,right-left,bottom-top],unowned=unowned)
    return {'accepted':True,'bodies':bodies,'original_proposal':blob,'independent_ruler':ruler,'actual_common_stem':shared,'actual_ink_claim':[left,top,right-left,bottom-top],'unowned_actual_ink':[],'expected_pitch_or_body_count_used':False,'reference_used':False,'exact_overprinting_on_owned_ink_not_certified':True}


def augment(gray,seg,u,staff_indices=None):
    out=copy.deepcopy(seg);added=[];accepted=[];rejected=[];consumed=set()
    for i,head in enumerate(seg['heads']):
        if i in consumed or not(.4*u<head['size'][0]<2*u and 1.5*u<head['size'][1]<6*u):continue
        x,y=head['center'];si=min(range(len(seg['staffs'])),key=lambda j:abs(np.mean(staff_lines(seg['staffs'][j],x))-y))
        if staff_indices is not None and si not in staff_indices:continue
        proof=read(gray,head,seg['staffs'][si],u)
        if not proof['accepted']:rejected.append({'original_head_id':i,'reason':proof['reason']});continue
        overlap={j for b in proof['bodies']for j,h in enumerate(seg['heads'])if j!=i and np.hypot(*(np.array(b['head']['center'])-h['center']))<.45*u}
        # A previous two-lobe split may cover the same original mask blob.
        # Consume such duplicate proposals only when their full rectangles
        # lie inside this independently proved complete actual-ink claim.
        claim=proof['actual_ink_claim'];lx,ty,cw,ch=claim;siblings=set()
        for j in overlap:
            h=seg['heads'][j];hx,hy=h['center'];hw,hh=h['size']
            if head.get('original_merged_head_id') is not None and h.get('original_merged_head_id')==head['original_merged_head_id'] and lx<=hx-hw/2 and hx+hw/2<=lx+cw and ty<=hy-hh/2 and hy+hh/2<=ty+ch:
                siblings.add(j)
        if overlap-siblings or overlap & consumed:
            rejected.append({'original_head_id':i,'reason':'split_body_overlaps_other_original_head'});continue
        consumed.update({i}|siblings)
        for j,b in enumerate(proof['bodies']):added.append({**b['head'],'source':'positive_filled_common_stem_cluster','original_fused_head_id':i,'filled_cluster_body_index':j,'filled_cluster_proof':b})
        accepted.append({'original_head_id':i,'consumed_proposal_ids':sorted({i}|siblings),'staff_index':si,'proof':proof})
    kept=[h for i,h in enumerate(seg['heads'])if i not in consumed]
    out['heads']=kept+added;out['filled_chord_cluster_recovery']={'accepted':accepted,'rejected':rejected,'activation_staff_indices':sorted(staff_indices)if staff_indices is not None else None,'reference_used':False};return out
