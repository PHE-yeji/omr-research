import json,sys,cv2
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round51'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_ledger_head_shapes import read
p=json.loads((ROOT/'round50/measure2-inventory.json').read_text());g=cv2.imread(p['source'],0);seg=json.loads(Path(p['segmentation']).read_text());rows=[]
for r in p['physical_head_inventory']:
    proof=read(g,r['head'],seg['staffs'][r['staff_index']],p['unit']);rows.append({'head_id':r['head_id'],'proof':proof});print(r['head_id'],[(q['kind'],round(q['iou'],3),round(q['kind_margin'],3),q['accepted'])for q in proof])
(ROOT/'round51/ledger-head-probe.json').write_text(json.dumps(rows,indent=2))
