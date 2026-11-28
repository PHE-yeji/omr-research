"""Inspect all source bars without grace-window filtering; no correction."""
import json,sys,time
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_complete_role_inventory import read
from source_staff_grid_prefix import extend
O=R/'round62/ordinary-inventory';O.mkdir(exist_ok=False);m=json.loads((R/'round61/new-work-satie/first-inference/manifest.json').read_text());records=[]
for row in m['pages']:
 t=time.time();case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,prefix=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));unit=json.loads((stage/'beam-graph.json').read_text())['unit'];tokens=json.loads((case/'tokens.json').read_text());p=read(g,seg,tokens,unit);(O/f'page{row["page"]}.json').write_text(json.dumps(p,indent=2));summary={'page':row['page'],'seconds':time.time()-t,'bars':[{'staff_indices':q['staff_indices'],'bounds':[v['x']for v in q['barlines']],'ordinary_roles':len(q['rows']),'issues':q['issues'],'source_graces':len(q.get('source_reduced_graces',[]))}for q in p['candidates']]};records.append(summary);(O/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(summary),flush=True)
(O/'results.json').write_text(json.dumps({'read_only_no_correction':True,'records':records},indent=2))
