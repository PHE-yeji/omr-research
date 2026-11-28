import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round56'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_bare_stem_value import read
p=json.loads((ROOT/'round55/whole-inventory-v1.json').read_text())[0];g=cv2.imread(str(Path(p['case'])/'source.png'),0);seg=json.loads((ROOT/'round55/page1-extended-segmentation.json').read_text());wide=next(q for q in p['wide']if q['head_id']==161);head=next(q['head']for q in wide['pair']['bodies']if q['kind']=='filled');d={};result=read(g,head,seg['staffs'][3],p['unit'],wide['pair']['bodies'],d);(ROOT/'round56/quarter-exclusion-diagnosis-v2.json').write_text(json.dumps({'result':result,'diagnostics':d},indent=2));print('accepted',result is not None,'diagnostics',sorted(d.get('scores',[]),key=lambda q:q['maximum_source_support'],reverse=True)[:4])
