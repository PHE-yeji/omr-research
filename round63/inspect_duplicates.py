import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_temporal_notes import read
from score_mapping import align
from source_ordinary_staff_clock import plain_duplicate
p=json.loads((R/'round63/page1-plan-v1.json').read_text());base,reject=align(ET.parse(p['inference_inputs']['primary']).getroot(),json.loads(Path(p['inference_inputs']['tokens']).read_text()));current=read(ET.parse(p['candidate']).getroot())
for mi in [6,14]:
 print('measure',mi)
 for i,n in enumerate(current):
  if n['measure']==mi and n['staff']=='1':print(i,{k:n[k]for k in ['step','octave','onset','voice','chord']},plain_duplicate(n['node']),ET.tostring(n['node'],encoding='unicode'))
 for n in base:
  if n['measure']==mi and n['staff']=='1':print('baseline',n['step'],n['chord'],n['token']['image_coordinates'])
