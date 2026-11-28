import json,sys,time
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_complete_role_inventory import read
from source_staff_grid_prefix import extend
OUT=ROOT/'round60';m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text())
for row in m['pages']:
 t=time.time();case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,prefix=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));u=json.loads((stage/'beam-graph.json').read_text())['unit'];tt=json.loads((case/'tokens.json').read_text());p=read(g,seg,tt,u);(OUT/f'page{row["page"]}-inventory-v3.json').write_text(json.dumps(p,indent=2));print(json.dumps({'page':row['page'],'seconds':time.time()-t,'bars':[{'bounds':[b['x']for b in c['barlines']],'staff_indices':c['staff_indices'],'heads':len(c['rows']),'issues':c['issues']}for c in p['candidates']]},indent=2),flush=True)
