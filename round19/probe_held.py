import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from dual_stem_values import trace
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from ledger_pitch import read as ledger
folder=ROOT/'round18/op27-full-entry';case=folder/'baseline/page-05';s=json.loads((ROOT/'round19/mask-cores-v1/segmentation.json').read_text());g=json.loads((ROOT/'round19/geometry-v1/source-events.json').read_text());b=json.loads((ROOT/'round19/geometry-v1/beam-graph.json').read_text());gray=cv2.imread(str(case/'source.png'),0)
notes,reject=align(ET.parse(case/'source.musicxml').getroot(),json.loads((case/'tokens.json').read_text()));assert not reject
aa,_=assign(notes,s,g['octave_spans'],gray,2,{1:0},written_index)
used={h['head_id']for a in g['attacks']for h in a['heads']}
rows=[]
for i,n in enumerate(notes):
    if n['measure']!=11 or n['staff']!='1':continue
    a=aa.get(i)
    if a and a['head_id']not in used:
        h=s['heads'][a['head_id']];row={'note':{k:v for k,v in n.items()if k not in ['node']},'head_id':a['head_id'],'head':h,'up':trace(gray,h,b['unit'],True),'down':trace(gray,h,b['unit'],False),'geometry':ledger(h,s['staffs'][a['staff_index']],n['clef'],gray)};rows.append(row)
        x,y=h['center'];cv2.imwrite(str(ROOT/'round19'/f'held-{a["head_id"]}.png'),gray[round(y-2*b['unit']):round(y+6*b['unit']),round(x-2*b['unit']):round(x+3*b['unit'])])
(ROOT/'round19/held-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'head':r['head_id'],'center':r['head']['center'],'size':r['head']['size'],'pitch':(r['note']['step'],r['note']['octave']),'up':r['up'],'down':r['down']}for r in rows],indent=2))
