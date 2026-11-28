"""Read-only unresolved hollow cluster and written pitch geometry."""
import json,sys
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_hollow_cluster_recovery import read
from source_staff_grid_prefix import extend
from source_small_clef_context import build as clefs,at
from source_consensus_staff_shapes import read as shapes
from source_consensus_ruler_pitch import read as pitch
O=R/'round64';m=json.loads((R/'round63/actual-complete-satie/manifest.json').read_text());row=m['pages'][1];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,prefix=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));u=json.loads((stage/'beam-graph.json').read_text())['unit'];tt=json.loads((case/'tokens.json').read_text());ctx=clefs(g,seg,tt);rows=[]
for q in seg['mask_core_recovery']['removed_invalid_heads']:
 si=min(range(len(seg['staffs'])),key=lambda i:abs(np.mean([p[1]for p in seg['staffs'][i]['points'][0]['source_lines']])-q['head']['center'][1]));p=read(g,q['head'],seg['staffs'][si],u);rows.append({'kind':'removed_cluster','old_id':q['old_id'],'staff_index':si,'proof':p})
for i,h in enumerate(seg['heads']):
 fits=shapes(g,h,seg['staffs'][0 if h['center'][1]<650 else 1],u);rows.append({'kind':'current_head','head_id':i,'head':h,'shape_competition':[{k:v for k,v in p.items()if k!='actual_line_proofs'}for p in fits]})
(O/'last-page-source-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'old_id':q['old_id'],'proof':q['proof']}for q in rows if q['kind']=='removed_cluster'],indent=2))
