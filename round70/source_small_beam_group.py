"""Positive reduced-head, real stem, and complete physical beam evidence."""
import cv2
import numpy as np
from source_consensus_preserved_grace import templates
from source_crosschecked_staff_ruler import measured_lines
from source_consensus_ruler_pitch import read as pitch
from source_extended_stem import stem
from beam_graph import physical_line
from beam_graph import runs


def body(gray,head,staff,u,contact,direction):
    ruler=measured_lines(gray,head,staff,u)
    if ruler is None:return None
    hx,hy=head['center'];xa,xb=max(0,round(hx-2*u)),min(gray.shape[1],round(hx+2*u));ya,yb=max(0,round(hy-2*u)),min(gray.shape[0],round(hy+2*u));actual=(gray[ya:yb,xa:xb]<140).astype('float32');valid=np.ones_like(actual);fits=[];up=direction=='up'
    for sy in ruler['lines']:
        a,b=max(0,round(sy-.12*u)-ya),min(valid.shape[0],round(sy+.12*u)+1-ya)
        if b>a:valid[a:b]=0
    # A whole head must explain both sides of the masked staff line. Using
    # just its own template rectangle lets a tiny partial lobe score highly.
    lo,hi=max(0,round(contact)-1-xa),min(valid.shape[1],round(contact)+2-xa)
    if hi>lo:valid[:,lo:hi]=0
    observed=actual*valid;head_mass=float(observed[max(0,round(hy-.65*u)-ya):min(valid.shape[0],round(hy+.65*u)+1-ya),max(0,round(hx-.75*u)-xa):min(valid.shape[1],round(hx+.75*u)+1-xa)].sum())
    for t in templates(round(u,1)):
        ink=t['ink'];h,w=ink.shape
        if h>actual.shape[0]or w>actual.shape[1]:continue
        inter=cv2.matchTemplate(observed,ink,cv2.TM_CCORR);mass=cv2.matchTemplate(valid,ink,cv2.TM_CCORR);score=inter/np.maximum(1,mass+head_mass-inter);yy,xx=np.indices(score.shape);cx=xx+xa+w//2;cy=yy+ya+h//2;score[(abs(cx-hx)>.4*u)|(abs(cy-hy)>.4*u)|(mass<.3*ink.sum())|(abs(cx+(1 if up else-1)*w/2-contact)>.15*u)]=-1;_,best,_,loc=cv2.minMaxLoc(score);fits.append({k:v for k,v in t.items()if k!='ink'}|{'iou':float(best),'center':[int(cx[loc[1],loc[0]]),int(cy[loc[1],loc[0]])],'size':[w,h]})
    fits.sort(key=lambda q:-q['iou'])
    if not fits:return None
    best=fits[0];other=max(q['iou']for q in fits if q['kind']!=best['kind']);normal=max(q['iou']for q in fits if q['scale']>=.95)
    if best['kind']!='filled'or best['scale']>.85 or best['iou']<=.8 or best['iou']-other<=.12 or best['iou']-normal<=.12:return None
    # A font's best-fit scale is not a physical staff spacing. Grace stems
    # may be shorter than2.4 times that font scale; require1.2 true spaces,
    # then prove their common actual beam independently below.
    h={'center':best['center'],'size':best['size']};ss=stem(gray,h,u/2,up)
    if ss is None or abs(ss['x']-contact)>.2*u:return None
    return {'head':h,'shape':best,'stem':ss,'ruler':ruler,'other_head_kind_margin':best['iou']-other,'normal_size_margin':best['iou']-normal,'reference_used':False}


def read(gray,seg,beam,u,staff_index,clef):
    fail=lambda why,**kw:{'accepted':False,'reason':why,'reference_used':False,**kw}
    attacks=sorted(beam['attacks'],key=lambda q:q['stem_x']);staff=seg['staffs'][staff_index];rows=[]
    if len(attacks)<2 or any(len(a['heads'])!=1 or len(a['head_ids'])!=1 for a in attacks):return fail('not_a_single_head_per_attack_group')
    for attack in attacks:
        source=attack['heads'][0];hi=source['head_id'];r=body(gray,seg['heads'][hi],staff,u,source['stem_x'],source['stem_direction'])
        if r is None:return fail('reduced_head_or_actual_stem_unproved',head_id=hi)
        geometry=pitch(gray,r['head'],staff,clef,u)
        if geometry is None:return fail('independent_source_pitch_unproved',head_id=hi)
        rows.append({**r,'head_id':hi,'pitch':geometry})
    if len({r['stem']['direction']for r in rows})!=1:return fail('mixed_stem_roles')
    aa,bb=rows[0]['stem'],rows[-1]['stem'];up=aa['direction']=='up';sign=1 if up else-1;line=physical_line((gray<110).astype('uint8')*255,[aa['x'],aa['free_y']+.15*u*sign,bb['x'],bb['free_y']+.15*u*sign],u)
    if line is None:return fail('complete_actual_thick_beam_unproved')
    support=[]
    for x in range(round(aa['x']),round(bb['x'])+1):
        y=line['slope']*x+line['intercept'];lo,hi=round(y-.4*u),round(y+.4*u)+1;ink=gray[lo:hi,x]<140
        support.append(any(b-a>=.18*u and lo+a-.1*u<=y<=lo+b+.1*u for a,b in runs(ink)))
    if np.mean(support)<.98 or max([b-a for a,b in runs([not s for s in support])]or[0])>.15*u:return fail('actual_small_beam_not_continuous')
    if any(abs(r['stem']['free_y']-(line['slope']*r['stem']['x']+line['intercept']))>.55*u for r in rows):return fail('actual_stem_does_not_end_on_same_beam')
    if abs(line['x_start']-aa['x'])>.8*u or abs(line['x_end']-bb['x'])>.8*u:return fail('physical_beam_extends_beyond_owned_stems')
    left=round(min(r['head']['center'][0]-r['head']['size'][0]/2 for r in rows)-.15*u);right=round(max(r['head']['center'][0]+r['head']['size'][0]/2 for r in rows)+.15*u)+1;top=round(min(min(r['head']['center'][1]-r['head']['size'][1]/2,r['stem']['free_y'])for r in rows)-.15*u);bottom=round(max(max(r['head']['center'][1]+r['head']['size'][1]/2,r['stem']['free_y'])for r in rows)+.15*u)+1
    if min(left,top)<0 or right>gray.shape[1]or bottom>gray.shape[0]:return fail('group_claim_touches_boundary')
    owned=np.zeros((bottom-top,right-left),np.uint8)
    for r in rows:
        f=r['shape'];ink=next(t['ink']for t in templates(round(u,1))if(t['kind'],t['font'],t['scale'])==(f['kind'],f['font'],f['scale']));h,w=ink.shape;lx,ty=f['center'][0]-w//2,f['center'][1]-h//2
        for py,px in zip(*np.where(ink)):
            y,x=ty+int(py)-top,lx+int(px)-left
            if 0<=y<owned.shape[0]and 0<=x<owned.shape[1]:owned[y,x]=1
    owned=cv2.dilate(owned,np.ones((3,3),np.uint8))
    for r in rows:
        s=r['stem'];a,b=max(0,round(min(s['head_y'],s['free_y']))-top),min(owned.shape[0],round(max(s['head_y'],s['free_y']))-top+1);lo,hi=max(0,round(s['x']-.12*u)-left),min(owned.shape[1],round(s['x']+.12*u)-left+1);owned[a:b,lo:hi]=1
        for sy in r['ruler']['lines']:
            a,b=max(0,round(sy-.12*u)-top),min(owned.shape[0],round(sy+.12*u)+1-top)
            if b>a:owned[a:b]=1
    for x in range(max(left,round(line['x_start'])),min(right,round(line['x_end'])+1)):
        y=line['slope']*x+line['intercept'];half=line['thickness']/2+1;owned[max(0,round(y-half)-top):min(owned.shape[0],round(y+half)-top+1),x-left]=1
    residual=(gray[top:bottom,left:right]<140).astype('uint8')*(1-owned);_,_,stats,_=cv2.connectedComponentsWithStats(residual);unowned=[list(map(int,q))for q in stats[1:]if q[4]>.025*u*u or q[2]>.6*u or q[3]>.2*u]
    if unowned:return fail('unowned_actual_ink_in_small_group',box=[left,top,right-left,bottom-top],unowned=unowned)
    return {'accepted':True,'rows':rows,'actual_rail':line,'source_claim_box':[left,top,right-left,bottom-top],'unowned_components':[],'source_head_count_not_from_model':True,'no_fixed_performance_time_or_tuplet_claimed':True,'reference_used':False,'exact_overprinting_not_certified':True}
