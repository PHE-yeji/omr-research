import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round55'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_backbone_values import read as backbone
from source_adjacent_whole import read
from source_quantized_clock import value
from source_contested_support import roles
from source_quantized_values import read as quantized
from source_scaled_flags import read as flag
from source_shared_clock import source_dots
p=json.loads((ROOT/'round55/whole-inventory-v1.json').read_text())[0];g=cv2.imread(str(Path(p['case'])/'source.png'),0);seg=json.loads((ROOT/'round55/page1-extended-segmentation.json').read_text());out=[]
for row in p['wide']:
    if not row['pair']:continue
    b=next(r for r in row['pair']['bodies']if r['kind']=='filled');h=b['head'];si=min(range(len(seg['staffs'])),key=lambda i:abs(sum(y for x,y in seg['staffs'][i]['points'][0]['source_lines'])/5-h['center'][1]));s=seg['staffs'][si];u=p['unit'];ss=b['actual_stems'][0];out.append({'head_id':row['head_id'],'head':h,'stem':ss,'value':value(g,h,s,u),'roles':roles(g,h,s,u),'quantized':quantized(g,h,s,u),'backbone_quarter':backbone(g,h,s,u,ss['direction']=='up','quarter',0),'flag':flag(g,h,s,u,ss['direction']=='up'),'dots':source_dots(g,h,u)})
(ROOT/'round55/body-value-diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
