import json,sys,time
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round56'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_body_inventory_v2 import read
from source_staff_grid_prefix import extend
from source_chord_partition import partition
m=json.loads((ROOT/'round55/actual-complete-schumann-v2/manifest.json').read_text());summaries=[]
for row in m['pages']:
    case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=json.loads((stage/'augmented-segmentation.json').read_text());g=cv2.imread(str(case/'source.png'),0);seg,audit=extend(g,seg);u=json.loads((stage/'beam-graph.json').read_text())['unit'];start=time.time();p=read(g,seg,json.loads((case/'tokens.json').read_text()),u)
    for c in p['candidates']:c['partitions']={s:partition([a for a in c['attacks']if a['staff']==s],4,u)for s in ['1','2']}
    (ROOT/f'round56/page{row["page"]}-competing-inventory.json').write_text(json.dumps(p,indent=2));summary={'page':row['page'],'seconds':time.time()-start,'candidates':[{'bars':[b['x']for b in c['barlines']],'staff':c['staff_indices'],'issues':c['issues'],'rows':[(r['id'],r['step'],r['octave'],r['value']['type'])for r in c['rows']],'partitions':{s:len(q)for s,q in c['partitions'].items()}}for c in p['candidates']]};summaries.append(summary);print(json.dumps(summary,indent=2),flush=True)
(ROOT/'round56/competing-inventory-summary.json').write_text(json.dumps(summaries,indent=2))
