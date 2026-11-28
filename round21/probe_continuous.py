import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round21'),str(ROOT/'rhythm')]
from continuous_stacks import read
c=ROOT/'round20/first-inference';b=json.loads((c/'page-04/beam-graph.json').read_text());im=cv2.imread(str(c/'baseline/page-04/source.png'),0);rows=[]
for bid in[6,10,11,37,45,46]:
    v=read(im,b['beams'][bid],b['unit']);rows.append({'beam_id':bid,'read':v});print(bid,None if v is None else(v['count'],[(round(r['slope'],3),round(r['intercept'],2))for r in v['actual_rails']]))
(ROOT/'round21/continuous-stack-probes.json').write_text(json.dumps(rows,indent=2))
