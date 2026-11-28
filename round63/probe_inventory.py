import json,sys,time
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round63'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_recovered_role_inventory import read
from source_staff_grid_prefix import extend
from source_joint_clock_projection import derive
O=R/'round63';m=json.loads((R/'round62/actual-complete-satie/manifest.json').read_text())
for row in m['pages']:
 case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,prefix=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));u=json.loads((stage/'beam-graph.json').read_text())['unit'];tt=json.loads((case/'tokens.json').read_text());t=time.time();p=read(g,seg,tt,u);(O/f'page{row["page"]}-inventory-v1.json').write_text(json.dumps(p,indent=2));ss=[]
 for c in p['candidates']:
  if not c['issues']:c['clock']=derive(c,u)
  ss.append({'staffs':c['staff_indices'],'bounds':[b['x']for b in c['barlines']],'roles':len(c['rows']),'issues':[i['reason']for i in c['issues']],'clock':{k:c['clock'][k]for k in ['accepted','distinct_clock_projections','source_written_totals']}if 'clock'in c else None})
 (O/f'page{row["page"]}-clocks-v1.json').write_text(json.dumps(p,indent=2));print(json.dumps({'page':row['page'],'seconds':time.time()-t,'bars':ss},indent=2),flush=True)
