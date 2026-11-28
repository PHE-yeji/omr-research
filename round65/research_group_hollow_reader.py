"""Recover source-confirmed hollow chord bodies removed as tall mask blobs.

The original removed region proposes the search, never an expected pitch or
body count. Every real enclosed white component, positive full glyph, shared
actual stem and remaining source ink must have a consistent owner.
"""
import copy,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_consensus_staff_shapes import read as shapes
from source_extended_stem import stem
from source_shared_clock import source_dots
from source_mixed_lobes import templates
from octave_lines import staff_lines
from research_chord_dot_ownership import read as complete_dots
from source_legacy_accidental_shapes import candidates as accidental_candidates


def contained(inner, outer):
 x,y,w,h=inner;a,b,ww,hh=outer
 return a<=x and b<=y and x+w<=a+ww and y+h<=b+hh


def disjoint(a,b):
 return a[0]+a[2]<=b[0]or b[0]+b[2]<=a[0]or a[1]+a[3]<=b[1]or b[1]+b[3]<=a[1]


def external_symbol_owner(gray,hole,bodies,claim,u):
 # A bounding search window is not a symbol claim. An external white region
 # needs one complete positive source glyph, wholly outside the head claim.
 # Recompute from current pixels; neither decoded accidentals nor old proof
 # boxes are accepted as owners.
 owners={}
 for body in bodies:
  for q in accidental_candidates(gray,body['head']['center'],u):
   c=q['classification'];box=q['box']
   if c['distance']<.6 and c['margin']>.6 and contained(hole['box'],box)and disjoint(box,claim):
    owners[tuple(box)]=q
 if len(owners)!=1:return None
 return {'hole':hole,'positive_source_symbol':next(iter(owners.values())),
         'entire_hole_box_inside_symbol':True,'entire_symbol_disjoint_from_head_ink_claim':True,
         'current_source_pixels_remeasured':True,'reference_used':False}


def read(gray,blob,staff,u):
 x,y=blob['center'];w,h=blob['size'];fail=lambda why,**kw:{'accepted':False,'reason':why,'reference_used':False,**kw}
 if not .4*u<w<2*u or not 1.5*u<h<6*u:return fail('removed_region_not_a_supported_tall_cluster')
 xa,xb=max(0,round(x-w/2-u)),min(gray.shape[1],round(x+w/2+u));ya,yb=max(0,round(y-h/2-u)),min(gray.shape[0],round(y+h/2+u));ink=(gray[ya:yb,xa:xb]<150).astype('uint8');n,lab,stats,centers=cv2.connectedComponentsWithStats(1-ink);holes=[];bodies=[]
 for k in range(1,n):
  a,b,ww,hh,area=map(int,stats[k]);cx,cy=centers[k];cx+=xa;cy+=ya
  if a==0 or b==0 or a+ww==ink.shape[1]or b+hh==ink.shape[0]or not .1*u<ww<1.1*u or not .1*u<hh<.9*u or area<.03*u*u:continue
  seed={'center':[cx,cy],'size':[u,.8*u]};fits=[q for q in shapes(gray,seed,staff,u)if q['accepted']and q['kind']=='half'and np.hypot(*(np.array(q['center'])-seed['center']))<.45*u];entry={'center':[float(cx),float(cy)],'box':[xa+a,ya+b,ww,hh],'area':area,'fits':fits};holes.append(entry)
  if len(fits)==1 and not any(np.hypot(*(np.array(fits[0]['center'])-q['shape']['center']))<.4*u for q in bodies):
   shape=fits[0];head={'center':shape['center'],'size':shape['size']};bodies.append({'head':head,'shape':shape,'actual_stems':[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None],'dots':source_dots(gray,head,u)})
 if len(bodies)<2:return fail('multiple_positive_hollow_bodies_not_proved',holes=holes)
 bodies.sort(key=lambda q:q['head']['center'][1]);xs=[q['head']['center'][0]for q in bodies];ys=[q['head']['center'][1]for q in bodies]
 if max(xs)-min(xs)>.5*u or any(not .5*u<b-a<1.7*u for a,b in zip(ys,ys[1:])):return fail('positive_bodies_not_one_supported_chord_column')
 for a,b in zip(bodies,bodies[1:]):
  point=[float(np.mean([a['head']['center'][0],b['head']['center'][0]])),float(np.mean([a['head']['center'][1],b['head']['center'][1]]))];seed={'center':point,'size':[u,.8*u]};rivals=[q for q in shapes(gray,seed,staff,u)if q['kind']=='filled'and q['accepted']and np.hypot(*(np.array(q['center'])-point))<.35*u]
  if rivals:return fail('additional_positive_filled_body_between_hollows',rivals=rivals)
 # The segmentation envelope must still be explained at both ends; erasing
 # one complete outer body cannot reduce the accepted chord silently.
 if abs((ys[0]+ys[-1])/2-y)>.3*u or min(q['head']['center'][1]-q['head']['size'][1]/2 for q in bodies)>y-h/2+.15*u or max(q['head']['center'][1]+q['head']['size'][1]/2 for q in bodies)<y+h/2-.15*u:return fail('original_cluster_vertical_extent_not_explained')
 if any(b['dots']is None for b in bodies)or len({len(b['dots'])for b in bodies})!=1:
  dotproof=complete_dots(gray,bodies,staff,u)
  if not dotproof['accepted']:return fail('source_dot_values_conflict',complete_dot_inventory=dotproof)
  for body,dots in zip(bodies,dotproof['assignments']):body['dots']=dots;body['complete_dot_inventory']=dotproof
 ss=[s for q in bodies for s in q['actual_stems']];groups=[]
 for s in ss:
  matching=[g for g in groups if g[0]['direction']==s['direction']and abs(g[0]['x']-s['x'])<.15*u and abs(g[0]['free_y']-s['free_y'])<.15*u]
  if matching:matching[0].append(s)
  else:groups.append([s])
 if len(groups)!=1:return fail('unique_physical_shared_stem_not_proved')
 group=groups[0];direction=group[0]['direction'];sx=float(np.median([s['x']for s in group]));free=float(np.median([s['free_y']for s in group]));up=direction=='up'
 if min(abs(free-q['head']['center'][1])for q in bodies)<=2.4*u:return fail('observed_stem_above_outermost_body_too_short')
 for q in bodies:
  hx,hy=q['head']['center'];expected=hx+(1 if up else-1)*q['head']['size'][0]/2
  if abs(sx-expected)>.25*u or(up and not free<hy)or(not up and not hy<free):return fail('hollow_body_not_attached_to_same_stem')
  yy=np.arange(round(min(hy,free)),round(max(hy,free))+1);support=float(np.any(gray[yy,round(sx)-1:round(sx)+2]<140,axis=1).mean())
  if support<.985:return fail('shared_stem_path_not_continuous')
  q['stem']={'x':sx,'head_y':hy,'free_y':free,'length_spaces':abs(hy-free)/u,'direction':direction,'actual_path_support':support,'same_physical_chord_stem':True}
 # Audit the original vertical envelope plus complete fitted bodies. The
 # only allowed ink is those glyphs, measured staff/ledger strokes and stem.
 left=round(min(q['head']['center'][0]-q['head']['size'][0]/2 for q in bodies)-.15*u);right=round(max(q['head']['center'][0]+q['head']['size'][0]/2 for q in bodies)+.15*u)+1
 top=round(min(y-h/2,min(q['head']['center'][1]-q['head']['size'][1]/2 for q in bodies))-.15*u);bottom=round(max(y+h/2,max(q['head']['center'][1]+q['head']['size'][1]/2 for q in bodies))+.15*u)+1
 if min(left,top)<0 or right>gray.shape[1]or bottom>gray.shape[0]:return fail('source_cluster_touches_image_boundary')
 owned=np.zeros((bottom-top,right-left),np.uint8);stroke_mask=np.zeros_like(owned)
 for q in bodies:
  shape=q['shape'];t=next(t for t in templates(round(u,1))if t['kind']=='half'and t['font']==shape['font']);a=t['ink'];hh,ww=a.shape;hx,hy=shape['center'];lx,ty=hx-ww//2,hy-hh//2
  for py,px in zip(*np.where(a)):
   yy,xx=ty+int(py)-top,lx+int(px)-left
   if 0<=yy<owned.shape[0]and 0<=xx<owned.shape[1]:owned[yy,xx]=1
  for p in shape['actual_line_proofs']['proofs']:
   yy=round(p['y'])-top;r=max(1,int(np.ceil(p.get('thin_run_pixels',p.get('thin_unique_run_pixels',1))/2)));a1,a2=max(0,yy-r),min(owned.shape[0],yy+r+1)
   if a2>a1:stroke_mask[a1:a2]=1
 owned=cv2.dilate(owned,np.ones((3,3),np.uint8));owned|=stroke_mask;a1,a2=max(0,round(sx-.15*u)-left),min(owned.shape[1],round(sx+.15*u)-left+1);owned[:,a1:a2]=1
 actual=(gray[top:bottom,left:right]<140).astype('uint8');residual=actual*(1-owned);_,_,boxes,_=cv2.connectedComponentsWithStats(residual);unowned=[list(map(int,b))for b in boxes[1:]if b[4]>.025*u*u or b[3]>.2*u or b[2]>.6*u]
 if unowned:return fail('unowned_actual_ink_in_removed_cluster',unowned_components=unowned,audit_box=[left,top,right-left,bottom-top])
 external_owners=[]
 for hole in holes:
  cx,cy=hole['center']
  if not any(abs(cx-q['head']['center'][0])<.7*u and abs(cy-q['head']['center'][1])<.65*u for q in bodies):
   owner=external_symbol_owner(gray,hole,bodies,[left,top,right-left,bottom-top],u)
   if owner is None:return fail('unowned_enclosed_component_in_cluster',unowned_hole=hole,audit_box=[left,top,right-left,bottom-top])
   external_owners.append(owner)
 return {'accepted':True,'bodies':bodies,'source_holes':holes,'source_original_blob':blob,'external_white_component_owners':external_owners,'actual_shared_stem':{'x':sx,'free_y':free,'direction':direction,'positive_direct_stem_count':len(group)},'source_ink_audit':{'box':[left,top,right-left,bottom-top],'unowned_components':unowned,'original_vertical_envelope_explained':True},'expected_pitch_or_count_used':False,'reference_used':False}

def augment(gray,seg,u):
 out=copy.deepcopy(seg);evidence=[];unresolved=[]
 for r in seg.get('mask_core_recovery',{}).get('removed_invalid_heads',[]):
  blob=r['head'];x,y=blob['center'];si=min(range(len(seg['staffs'])),key=lambda i:abs(np.mean(staff_lines(seg['staffs'][i],x))-y));proof=read(gray,blob,seg['staffs'][si],u)
  if not proof['accepted']:unresolved.append({'old_id':r['old_id'],'staff_index':si,'head':blob,'reason':proof['reason']});continue
  if any(np.hypot(*(np.array(q['head']['center'])-h['center']))<.5*u for q in proof['bodies']for h in out['heads']):unresolved.append({'old_id':r['old_id'],'staff_index':si,'head':blob,'reason':'recovered_body_overlaps_existing_head'});continue
  for i,q in enumerate(proof['bodies']):out['heads'].append({**q['head'],'source':'positive_removed_hollow_chord_body','original_removed_head_id':r['old_id'],'hollow_cluster_body_index':i,'hollow_cluster_staff_index':si,'hollow_cluster_proof':q})
  evidence.append({'old_id':r['old_id'],'staff_index':si,'proof':proof})
 out['hollow_cluster_recovery']={'accepted':evidence,'unresolved_removed_regions':unresolved,'reference_used':False};return out
