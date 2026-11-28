"""Source-pixel investigation of possible earlier accidental carry."""
import json,sys
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];O=R/'round70';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_consensus_staff_shapes import read as shapes
from source_extended_stem import stem
from source_mixed_lobes import templates
from source_quantized_clock import physical_bars
from source_small_clef_context import build as clefs,at
from source_legacy_header_key import read as key_read
load=lambda p:json.loads(Path(p).read_text());row=load(R/'round68/op48-recovered-complete-v1/manifest.json')['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=load(stage/'augmented-segmentation.json');u=load(stage/'beam-graph.json')['unit'];g=cv2.imread(str(case/'source.png'),0);p=load(O/'small-group-source-controls-v5/positive.json');target=p['rows'][0];hx,hy=target['head']['center'];si=6;staff=seg['staffs'][si];bars=physical_bars(g,staff,seg['staffs'][si+1],hx,u);left=max(q['x']for q in bars if q['x']<hx-u);right=min(q['x']for q in bars if q['x']>hx+u);xa,xb=round(left+.25*u),round(hx-.7*u);ya,yb=round(hy-u),round(hy+u)+1;actual=(g[ya:yb,xa:xb]<140).astype('uint8');owned=np.zeros_like(actual);body_proofs=[];failures=[]
for hi,h in enumerate(seg['heads']):
 x,y=h['center']
 if not xa-u<x<xb+u or not hy-12*u<y<hy+12*u:continue
 fits=[f for f in shapes(g,h,staff,u)if f['accepted']and np.hypot(*(np.array(f['center'])-h['center']))<.35*u]
 if len(fits)!=1:continue
 f=fits[0];hh={'center':f['center'],'size':f['size']};ss=[s for up in [True,False]if(s:=stem(g,hh,u,up))is not None]
 if len(ss)!=1:continue
 s=ss[0];t=next(t['ink']for t in templates(round(u,1))if t['kind']==f['kind']and t['font']==f['font']);hheight,ww=t.shape;lx,ty=f['center'][0]-ww//2,f['center'][1]-hheight//2;mask=np.zeros_like(owned)
 for py,px in zip(*np.where(t)):
  yy,xx=ty+int(py)-ya,lx+int(px)-xa
  if 0<=yy<mask.shape[0]and 0<=xx<mask.shape[1]:mask[yy,xx]=1
 mask=cv2.dilate(mask,np.ones((3,3),np.uint8));owned|=mask;low,high=sorted([s['head_y'],s['free_y']]);a,b=max(0,round(low)-ya),min(owned.shape[0],round(high)+1-ya);lo,hi2=max(0,round(s['x']-.13*u)-xa),min(owned.shape[1],round(s['x']+.13*u)+1-xa)
 if b>a and hi2>lo:owned[a:b,lo:hi2]=1
 body_proofs.append({'id':hi,'head':hh,'shape':f,'stem':s})
for line in target['ruler']['lines'][:5]:
 a,b=max(0,round(line-.12*u)-ya),min(owned.shape[0],round(line+.12*u)+1-ya)
 if b>a:owned[a:b]=1
residual=actual*(1-owned);_,_,stats,_=cv2.connectedComponentsWithStats(residual);unowned=[list(map(int,q))for q in stats[1:]if q[4]>3];ctx=clefs(g,seg,load(case/'tokens.json'));cp=at(ctx,si,hx);headers=[q for q in ctx['by_staff'][si]if q['accepted']];key=key_read(g,staff,headers[0],seg['heads'],u)if len(headers)==1 else None;q={'source_box':[xa,ya,xb-xa,yb-ya],'source_bar_bounds':[left,right],'head_and_stem_owners':body_proofs,'unowned_components':unowned,'source_key':key,'source_clef':cp,'reference_used':False};(O/'accidental-lane-probe-v1.json').write_text(json.dumps(q,indent=2));cv2.imwrite(str(O/'accidental-lane-residual-v1.png'),255-residual*255);print(json.dumps({'box':q['source_box'],'owners':[q['id']for q in body_proofs],'unowned':unowned,'key':None if key is None else key['fifths']},indent=2))
