import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from beam_graph import runs
m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());g=cv2.imread(str(Path(m['pages'][0]['case'])/'source.png'),0);u=19.205557600294412
rows=[]
for x in[1505,1520,1560,1570,1600,1620]:
    rr=[{'y_start':1460+a,'y_end':1460+b,'thickness':b-a}for a,b in runs(g[1460:1510,x]<130)];rows.append({'x':x,'runs':rr,'minimum_rail_thickness':.22*u})
(ROOT/'round60/rail-thickness-diagnosis.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
