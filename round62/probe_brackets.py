import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'rhythm'),str(R/'scripts')]
from octave_lines import staff_lines
from score_mapping import align
O=R/'round62';m=json.loads((R/'round61/new-work-satie/first-inference/manifest.json').read_text());rows=[]
for page in m['pages']:
 c=Path(page['case']);g=cv2.imread(str(c/'source.png'),0);seg=json.loads((c/'segmentation.json').read_text());tt=json.loads((c/'tokens.json').read_text());base,reject=align(ET.parse(c/'source.musicxml').getroot(),tt)
 for si in range(0,len(seg['staffs'])-1,2):
  staff=seg['staffs'][si];ys=staff_lines(staff,g.shape[1]/2);u=np.mean(np.diff(ys));top=ys[0];ya,yb=map(round,[max(0,top-6*u),top-.4*u]);ink=(g[ya:yb]<150).astype('uint8')*255;hh=cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((1,round(4*u)),np.uint8));_,_,stats,_=cv2.connectedComponentsWithStats(hh);lines=[]
  for x,y,w,h,area in stats[1:]:
   x,y,w,h,area=map(int,[x,y,w,h,area]);y+=ya
   if w>6*u and h<.3*u:
    crop=g[max(0,y-round(1.5*u)):min(g.shape[0],y+round(2*u)),max(0,x-round(.5*u)):min(g.shape[1],x+w+round(.5*u))];path=O/f'bracket-{page["page"]}-{si}-{x}-{y}.png';cv2.imwrite(str(path),crop);lines.append({'box':[x,y,w,h],'crop':str(path)})
  nearby=[{'rhythm':t['rhythm'],'point':t.get('image_coordinates')}for voice in tt for t in voice if t.get('image_coordinates')and abs(t['image_coordinates'][1]-top)<6*u and 'volta'in t['rhythm'].lower()]
  votes=[(n['measure'],n['token']['image_coordinates'])for n in base if n['token'].get('image_coordinates')and top-4*u<n['token']['image_coordinates'][1]<staff_lines(seg['staffs'][si+1],g.shape[1]/2)[-1]+4*u]
  rows.append({'page':page['page'],'staff_index':si,'unit':u,'top':top,'points':staff['points'],'lines':lines,'volta_tokens':nearby,'votes':votes})
(O/'bracket-probe-v1.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{k:v for k,v in q.items()if k not in ['points','votes']}for q in rows],indent=2))
