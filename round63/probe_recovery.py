import json,sys,time
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round63'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_hollow_cluster_recovery import augment
O=R/'round63';m=json.loads((R/'round62/actual-complete-satie/manifest.json').read_text())
for row in m['pages']:
 case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;t=time.time();g=cv2.imread(str(case/'source.png'),0);seg=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];out=augment(g,seg,u);(O/f'page{row["page"]}-recovery-v1.json').write_text(json.dumps(out,indent=2));print(json.dumps({'page':row['page'],'seconds':time.time()-t,'accepted':[(p['old_id'],len(p['proof']['bodies']))for p in out['hollow_cluster_recovery']['accepted']],'unresolved':out['hollow_cluster_recovery']['unresolved_removed_regions']},indent=2),flush=True)
