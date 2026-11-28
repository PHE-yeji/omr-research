"""Read ordinary source columns without using a predicted pitch or count."""
import cv2
import numpy as np
from octave_lines import staff_lines
from source_consensus_staff_shapes import read as shapes
from source_consensus_ruler_pitch import read as pitch
from source_extended_stem import stem
from source_quantized_clock import value
from source_mixed_lobes import templates
from source_complete_chord_dots import read as dots


def ledger_chain(gray,head,shape,u):
    """Prove every intervening ledger, including ones occupied by other heads."""
    ruler=shape['actual_line_proofs'];ys=ruler['lines'][:5];unit=ruler['ruler_unit'];x,y=head['center'];side=-1 if y<ys[0]else 1;edge=ys[0]if side<0 else ys[-1];distance=side*(y-edge);rows=[]
    if ys[0]<=y<=ys[-1]:return {'accepted':True,'strokes':[],'outside_spaces':0,'reference_used':False}
    for level in range(1,int(np.floor(distance/unit+.2))+1):
        predicted=edge+side*level*unit;ya,yb=max(0,round(predicted-.22*unit)),min(gray.shape[0],round(predicted+.22*unit)+1);left,right=round(x-1.25*unit),round(x+1.25*unit)
        if min(left,ya)<0 or right>=gray.shape[1]or yb<=ya:return {'accepted':False,'reason':'ledger_chain_touches_boundary'}
        # Thin wings outside a full head body must agree at the same row.
        half=shape['size'][0]/2;inner=half+.05*unit;outer=half+.18*unit;wings=[(round(x-outer),round(x-inner)),(round(x+inner),round(x+outer))];supports=[np.mean(gray[ya:yb,a:b+1]<140,axis=1)for a,b in wings];ok=(supports[0]>=.8)&(supports[1]>=.8);hits=np.flatnonzero(ok)
        if not len(hits)or hits[-1]-hits[0]>.25*unit:return {'accepted':False,'reason':'complete_ledger_chain_missing_or_ambiguous','failed_level':level}
        yy=ya+float(hits.mean());line=np.any(gray[ya+int(hits[0]):ya+int(hits[-1])+1,left:right+1]<140,axis=0);center=round(x)-left
        if not line[center]:return {'accepted':False,'reason':'ledger_chain_not_connected_through_head_column'}
        a=b=center
        while a>0 and line[a-1]:a-=1
        while b+1<len(line)and line[b+1]:b+=1
        if min(x-(left+a),left+b-x)<.8*unit:return {'accepted':False,'reason':'ledger_chain_wings_too_short'}
        rows.append({'level':level,'side':side,'y':yy,'predicted_y':predicted,'x_bounds':[left+a,left+b],'thin_pixels':len(hits),'independent_wing_support':[float(q[hits].min())for q in supports]})
    return {'accepted':True,'strokes':rows,'outside_spaces':distance/unit,'all_intervening_ledgers_proved':True,'reference_used':False}


def candidates(gray,seg,si,points,u,clef,cache=None):
    cache={}if cache is None else cache;xx=[p[0]for p in points];yy=[p[1]for p in points];staff=seg['staffs'][si];pool=[]
    for hi,raw in enumerate(seg['heads']):
        x,y=raw['center']
        if not min(xx)-1.5*u<x<max(xx)+1.5*u or not min(yy)-3*u<y<max(yy)+3*u:continue
        key=(si,hi)
        if key not in cache:
            fits=[f for f in shapes(gray,raw,staff,u)if f['accepted']and np.hypot(*(np.array(f['center'])-raw['center']))<.4*u];entry=None
            if len(fits)==1:
                f=fits[0];head={'center':f['center'],'size':f['size']};ss=[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None];geometry=pitch(gray,head,staff,clef,u,f);vv=value(gray,head,staff,u)
                if len(ss)==1 and geometry is not None and vv is not None and vv['beam_level']==0 and vv['type']in ['quarter','half']and(f['kind']=='filled')==(vv['type']=='quarter'):
                    chain=ledger_chain(gray,head,f,u)
                    if chain['accepted']:entry={'id':hi,'head':head,'shape':f,'geometry':geometry,'stem':ss[0],'value':vv,'ledger_chain':chain}
            cache[key]=entry
        if cache[key]is not None:pool.append(cache[key])
    groups=[]
    for r in pool:
        s=r['stem'];near=[q for q in groups if q[0]['stem']['direction']==s['direction']and abs(q[0]['stem']['x']-s['x'])<.15*u and abs(q[0]['stem']['free_y']-s['free_y'])<.15*u]
        if near:near[0].append(r)
        else:groups.append([r])
    return groups


def complete(gray,rows,staff,u):
    """A complete actual ink claim rejects an unsegmented extra body or sign."""
    fail=lambda reason,**kw:{'accepted':False,'reason':reason,'reference_used':False,**kw}
    if not rows:return fail('no_source_column')
    s=rows[0]['stem'];sx=float(np.median([r['stem']['x']for r in rows]));free=float(np.median([r['stem']['free_y']for r in rows]));up=s['direction']=='up';outer=max(rows,key=lambda r:abs(r['head']['center'][1]-free));hy=outer['head']['center'][1]
    if any(r['stem']['direction']!=s['direction']or abs(r['stem']['x']-sx)>.15*u or abs(r['stem']['free_y']-free)>.15*u for r in rows):return fail('column_stem_not_unique')
    if len({r['value']['type']for r in rows})!=1:return fail('mixed_head_roles_not_owned')
    dp=dots(gray,rows,staff,u)
    if not dp['accepted']or any(len(dd)!=r['value']['dots']for r,dd in zip(rows,dp['assignments'])):return fail('complete_source_dot_inventory_not_owned')
    last=miss=0
    for d in range(round(2*u)):
        yy=round(hy+(d if up else-d))
        if not 0<=yy<gray.shape[0]:return fail('outer_stem_boundary')
        if np.any(gray[yy,round(sx)-1:round(sx)+2]<140):last=d;miss=0
        else:
            miss+=1
            if miss>max(1,round(.1*u)):break
    if last>.8*u:return fail('stem_continues_beyond_outermost_owned_head')
    left,right=round(sx-1.55*u),round(sx+1.55*u)+1;top=round(min([free]+[r['head']['center'][1]-r['head']['size'][1]/2 for r in rows])-.15*u);bottom=round(max([free]+[r['head']['center'][1]+r['head']['size'][1]/2 for r in rows])+.15*u)+1
    if min(left,top)<0 or right>gray.shape[1]or bottom>gray.shape[0]:return fail('column_claim_boundary')
    owned=np.zeros((bottom-top,right-left),np.uint8)
    for r in rows:
        f=r['shape'];t=next(t['ink']for t in templates(round(u,1))if t['font']==f['font']and t['kind']==f['kind']);hh,ww=t.shape;lx,ty=f['center'][0]-ww//2,f['center'][1]-hh//2
        for py,px in zip(*np.where(t)):
            y,x=ty+int(py)-top,lx+int(px)-left
            if 0<=y<owned.shape[0]and 0<=x<owned.shape[1]:owned[y,x]=1
    owned=cv2.dilate(owned,np.ones((3,3),np.uint8));owned[:,max(0,round(sx-.15*u)-left):min(owned.shape[1],round(sx+.15*u)-left+1)]=1
    for r in rows:
        for line in r['shape']['actual_line_proofs']['proofs'][:5]:
            a,b=max(0,round(line['y']-.12*u)-top),min(owned.shape[0],round(line['y']+.12*u)+1-top)
            if b>a:owned[a:b]=1
        for line in r['ledger_chain']['strokes']:
            a,b=max(0,round(line['y']-.12*u)-top),min(owned.shape[0],round(line['y']+.12*u)+1-top);lo,hi=max(0,line['x_bounds'][0]-left),min(owned.shape[1],line['x_bounds'][1]+1-left)
            if b>a and hi>lo:owned[a:b,lo:hi]=1
    for boxes in dp['assignments']:
        for x,y,w,h in boxes:
            a,b=max(0,y-top-1),min(owned.shape[0],y+h-top+1);lo,hi=max(0,x-left-1),min(owned.shape[1],x+w-left+1)
            if b>a and hi>lo:owned[a:b,lo:hi]=1
    residual=(gray[top:bottom,left:right]<140).astype('uint8')*(1-owned);_,_,stats,_=cv2.connectedComponentsWithStats(residual);unowned=[list(map(int,q))for q in stats[1:]if q[4]>.025*u*u or q[2]>.6*u or q[3]>.2*u]
    if unowned:return fail('unowned_actual_ink_in_complete_column',unowned=unowned,box=[left,top,right-left,bottom-top])
    return {'accepted':True,'box':[left,top,right-left,bottom-top],'shared_stem':{'x':sx,'free_y':free,'direction':s['direction']},'body_ids':[r['id']for r in rows],'complete_dot_inventory':dp,'unowned_components':[],'source_outer_stem_end_proved':True,'reference_used':False,'expected_pitch_or_count_used':False,'exact_overprinting_not_certified':True}
