"""Investigate complete reduced-head beam evidence; no XML is changed."""
import json,sys
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];O=R/'round70';sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_consensus_preserved_grace import templates
from source_crosschecked_staff_ruler import measured_lines
from source_extended_stem import stem
from source_consensus_ruler_pitch import read as pitch
from source_small_clef_context import build as clefs,at
from octave_lines import staff_lines
load=lambda p:json.loads(Path(p).read_text());m=load(R/'round68/op48-recovered-complete-v1/manifest.json');row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=load(stage/'augmented-segmentation.json');beams=load(stage/'beam-graph.json');u=beams['unit'];g=cv2.imread(str(case/'source.png'),0);ctx=clefs(g,seg,load(case/'tokens.json'));rows=[]
for hi in [130,134,129,122,128]:
 owner=[h for beam in beams['beams']for attack in beam['attacks']for h in attack['heads']if h['head_id']==hi];assert len(owner)==1;source_stem=owner[0];sx=source_stem['stem_x'];up=source_stem['stem_direction']=='up'
 head=seg['heads'][hi];hx,hy=head['center'];si=min(range(len(seg['staffs'])),key=lambda j:abs(np.mean(staff_lines(seg['staffs'][j],hx))-hy));staff=seg['staffs'][si];lines=measured_lines(g,head,staff,u);cp=at(ctx,si,hx);xa,xb=round(hx-2*u),round(hx+2*u);ya,yb=round(hy-2*u),round(hy+2*u);actual=(g[ya:yb,xa:xb]<140).astype('float32');valid=np.ones_like(actual);fits=[]
 for sy in lines['lines']:
  a,b=max(0,round(sy-.12*u)-ya),min(valid.shape[0],round(sy+.12*u)+1-ya)
  if b>a:valid[a:b]=0
 for t in templates(round(u,1)):
  ink=t['ink'];h,w=ink.shape
  if h>actual.shape[0]or w>actual.shape[1]:continue
  inter=cv2.matchTemplate(actual*valid,ink,cv2.TM_CCORR);mass=cv2.matchTemplate(valid,ink,cv2.TM_CCORR);count=cv2.matchTemplate(actual*valid,np.ones_like(ink),cv2.TM_CCORR);score=inter/np.maximum(1,mass+count-inter);yy,xx=np.indices(score.shape);cx=xx+xa+w//2;cy=yy+ya+h//2;score[(abs(cx-hx)>.4*u)|(abs(cy-hy)>.4*u)|(mass<.3*ink.sum())|(abs(cx+(1 if up else-1)*w/2-sx)>.15*u)]=-1;_,best,_,loc=cv2.minMaxLoc(score);fits.append({k:v for k,v in t.items()if k!='ink'}|{'iou':float(best),'center':[int(cx[loc[1],loc[0]]),int(cy[loc[1],loc[0]])],'size':[w,h]})
 fits.sort(key=lambda q:-q['iou']);f=fits[0];hh={'center':f['center'],'size':f['size']};rival=max(q['iou']for q in fits if q['kind']!=f['kind']);normal=max(q['iou']for q in fits if q['scale']>=.95);ss=[s for up in [True,False]if(s:=stem(g,hh,u*f['scale'],up))is not None];p=pitch(g,hh,staff,cp[0],u)if cp else None;rows.append({'id':hi,'staff_index':si,'head':head,'fit':f,'other_kind_margin':f['iou']-rival,'normal_size_margin':f['iou']-normal,'stems':ss,'pitch':p})
(O/'small-group-probe-v2.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'id':q['id'],'fit':q['fit'],'other_kind_margin':q['other_kind_margin'],'normal_size_margin':q['normal_size_margin'],'pitch':q['pitch']['index']if q['pitch']else None,'stems':q['stems']}for q in rows],indent=2))
