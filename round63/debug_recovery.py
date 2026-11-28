import json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round63'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_hollow_cluster_recovery import read
O=R/'round63';m=json.loads((R/'round62/actual-complete-satie/manifest.json').read_text());row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];blob=next(q['head']for q in seg['mask_core_recovery']['removed_invalid_heads']if q['old_id']==192);g=cv2.imread(str(case/'source.png'),0);p=read(g,blob,seg['staffs'][1],u);print(json.dumps(p,indent=2));(O/'debug-real-recovery-v1.json').write_text(json.dumps(p,indent=2))
