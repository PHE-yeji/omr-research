import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_owned_beam_numerals import complete_curves
m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());g=cv2.imread(str(Path(m['pages'][0]['case'])/'source.png'),0);q=json.loads((ROOT/'round60/page1-inventory-v3.json').read_text());c=next(c for c in q['candidates']if c['staff_indices']==[2,3]and c['barlines'][0]['x']==1439);rows=c['rows'];u=19.205557600294412;out=[]
for box in [[1470,1400,1650,1510],[1350,1380,1740,1520],[800,1380,1740,1520],[0,1380,1955,1520]]:
    proof=complete_curves(g,u,box,rows);out.append({'input_box':box,'curves':proof})
ink=(g[1400:1520,1000:1700]<130).astype(np.uint8);_,labels,stats,_=cv2.connectedComponentsWithStats(ink);label=int(labels[1467-1400,1535-1000]);stats_row=list(map(int,stats[label]));yy,xx=np.where(labels==label);out.append({'full_probe_component_box':stats_row,'x_offset':1000,'y_offset':1400,'label':label})
(ROOT/'round60/curve-domain-probe-v1.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
