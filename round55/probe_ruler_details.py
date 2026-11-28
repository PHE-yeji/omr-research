import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round55'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_ledger_head_shapes import measured_lines
from source_ruler_pitch import read
from source_small_clef_context import build,at
p=json.loads((ROOT/'round55/whole-inventory-v1.json').read_text())[0];g=cv2.imread(str(Path(p['case'])/'source.png'),0);seg=json.loads((ROOT/'round55/page1-extended-segmentation.json').read_text());tt=json.loads((Path(p['case'])/'tokens.json').read_text());context=build(g,seg,tt);out=[]
for row in p['wide']:
    if row['head_id']not in [1,159,161]:continue
    si=3 if row['head_id']in [159,161]else 7;s=seg['staffs'][si]
    for b in row['pair']['bodies']:
        h=b['head'];cp=at(context,si,h['center'][0]);out.append({'head_id':row['head_id'],'head':h,'clef':cp[0]if cp else None,'actual_lines':measured_lines(g,h,s,p['unit']),'pitch':read(g,h,s,cp[0],p['unit'])if cp else None})
(ROOT/'round55/ruler-details.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
