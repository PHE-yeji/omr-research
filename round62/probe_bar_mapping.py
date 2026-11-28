import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'rhythm'),str(R/'scripts')]
from source_paired_clock import physical_bars
from octave_lines import staff_lines
from score_mapping import align
O=R/'round62';m=json.loads((R/'round61/new-work-satie/first-inference/manifest.json').read_text());rows=[]
for page in m['pages']:
 c=Path(page['case']);g=cv2.imread(str(c/'source.png'),0);seg=json.loads((c/'segmentation.json').read_text());tt=json.loads((c/'tokens.json').read_text());base,reject=align(ET.parse(c/'source.musicxml').getroot(),tt)
 for si in range(0,len(seg['staffs'])-1,2):
  st=seg['staffs'][si];x=np.mean([p['source_lines'][0][0]for p in st['points']]);u=np.mean(np.diff(staff_lines(st,x)));bars=physical_bars(g,st,seg['staffs'][si+1],x,u);spans=[]
  for left,right in zip(bars,bars[1:]):
   if right['x']-left['x']<2*u:continue
   votes=[]
   for n in base:
    pt=n['token'].get('image_coordinates')
    if not pt:continue
    xx,yy=pt;eligible=[j for j in range(len(seg['staffs']))if j%2==int(n['staff'])-1];nearest=min(eligible,key=lambda j:abs(np.mean(staff_lines(seg['staffs'][j],xx))-yy))
    if nearest//2==si//2 and left['x']<xx<right['x']:votes.append(page['xml_boundary_measure_map'].get(str(n['measure']),page['xml_boundary_measure_map'].get(n['measure'])))
   spans.append({'left':left['x'],'right':right['x'],'votes':votes})
  rows.append({'page':page['page'],'staff_index':si,'unit':u,'staff_left':min(p['source_lines'][0][0]for p in st['points']),'staff_right':max(p['source_lines'][0][0]for p in st['points']),'bars':bars,'spans':spans})
(O/'bar-mapping-v1.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
