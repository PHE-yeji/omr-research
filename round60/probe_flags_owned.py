"""Diagnostic complete connected flag component, original-pixel ownership."""
import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_fast_flags import read as flag
from source_backbone_values import stem
from source_crosschecked_staff_ruler import measured_lines
m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());r=m['pages'][0];stage=Path(r['candidate_before_complete_lane']).parent;case=Path(r['case']);s=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];g=cv2.imread(str(case/'source.png'),0);out=[]
for hid,si in[(182,3),(191,2)]:
 h=s['heads'][hid];st=s['staffs'][si];ss=stem(g,h,u,True);x,fy,hy=ss['x'],ss['free_y'],ss['head_y'];xa,xb=round(x-.2*u),round(x+2*u);ya,yb=round(fy-.5*u),round(hy-.45*u);ink=(g[ya:yb,xa:xb]<140).astype(np.uint8);ruler=measured_lines(g,h,st,u)
 for sy in ruler['lines']:
  lo,hi=max(0,round(sy-.12*u)-ya),min(ink.shape[0],round(sy+.12*u)+1-ya)
  if hi>lo:ink[lo:hi]=0
 stemcol=round(x)-xa;work=ink.copy();work[:,max(0,stemcol-round(.16*u)):stemcol+round(.16*u)+1]=0;_,labels,stats,_=cv2.connectedComponentsWithStats(work)
 comp=[]
 for i,(xx,yy,w,hh,area)in enumerate(stats[1:],1):
  comp.append({'label':i,'box':[xa+int(xx),ya+int(yy),int(w),int(hh)],'area':int(area),'near_free_stem':bool(xx<.35*u and abs(ya+yy-fy)<.35*u)})
 out.append({'hid':hid,'stem':ss,'source_box':[xa,ya,xb,yb],'components':comp,'flag':flag(g,h,st,u,True)})
(ROOT/'round60/flag-components-v2.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
