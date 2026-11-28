"""Inspect source geometry for local note identities; reference not imported."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from score_mapping import align
from ledger_pitch import read
from octave_lines import staff_lines
c=ROOT/'round20/first-inference/baseline/page-04';cache=ROOT/'round20/first-inference/page-04';s=json.loads((cache/'augmented-segmentation.json').read_text());gray=cv2.imread(str(c/'source.png'),0);notes,reject=align(ET.parse(c/'source.musicxml').getroot(),json.loads((c/'tokens.json').read_text()));assert not reject
rows=[]
for n in notes:
    if n['measure']!=10 or n['staff']!='1':continue
    point=n['token']['image_coordinates'];si=min(range(0,len(s['staffs']),2),key=lambda i:abs(sum(staff_lines(s['staffs'][i],point[0]))/5-point[1]));staff=s['staffs'][si];u=(staff_lines(staff,point[0])[-1]-staff_lines(staff,point[0])[0])/4
    options=sorted([(abs(h['center'][0]-point[0])/u,hi,h)for hi,h in enumerate(s['heads'])if abs(h['center'][0]-point[0])<u and abs(h['center'][1]-point[1])<4*u],key=lambda x:x[0])
    rows.append({'token':n['token']['token_index'],'model_pitch':[n['step'],n['octave']],'point':point,'staff_index':si,'options':[{'head_id':hi,'center':h['center'],'dx':dx,'read':read(h,staff,n['clef'],gray)}for dx,hi,h in options]})
(ROOT/'round20/low-pitch-probes.json').write_text(json.dumps(rows,indent=2))
print(json.dumps([r for i,r in enumerate(rows)if i in[5,11,17,23]],indent=2))
