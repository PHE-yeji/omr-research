"""Diagnostic: inspect independently measured barline/curve intersections."""
import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_paired_clock import physical_bars
from PIL import Image
m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());p=m['pages'][0];stage=Path(p['candidate_before_complete_lane']).parent;case=Path(p['case']);s=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];g=cv2.imread(str(case/'source.png'),0);bars=physical_bars(g,s['staffs'][2],s['staffs'][3],1500,u);work=g.copy()
for b in bars:
 x,y,w,h=b['source_box'];work[y:y+h,x:x+w]=255
xa,ya,xb,yb=1300,1400,1740,1540;ink=(work[ya:yb,xa:xb]<130).astype(np.uint8);_,labels,stats,_=cv2.connectedComponentsWithStats(ink);out=[]
for i,(x,y,w,h,area)in enumerate(stats[1:],1):
 if w<30:continue
 yy,xx=np.where(labels==i);rows=[]
 for j in range(int(x),int(x+w)):
  ys=np.sort(yy[xx==j]);rows.append([xa+j,float(np.median(ys))+ya,len(ys),bool(np.max(np.diff(ys),initial=0)<=1.1)])
 a=np.asarray(rows);t=(a[:,0]-a[0,0])/(w-1);poly=np.polyfit(t,a[:,1],2)
 out.append({'box':[xa+int(x),ya+int(y),int(w),int(h)],'area':int(area),'profile':rows,'vertex':float(-poly[1]/(2*poly[0])),'sag':float(abs(poly[0])/4),'rms':float(np.sqrt(np.mean((a[:,1]-np.polyval(poly,t))**2)))})
(ROOT/'round60/separated-curve-probe.json').write_text(json.dumps({'barlines':bars,'components':out,'diagnostic_only_modified_copy_not_input':True},indent=2));Image.fromarray(work).crop((1300,1400,1740,1540)).save(ROOT/'round60/separated-curve-probe.png');print([(q['box'],q['vertex'],q['sag'],q['rms'])for q in out])
