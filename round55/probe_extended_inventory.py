import json,sys,time
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round55'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_staff_grid_prefix import extend
from source_complete_body_inventory import read
from source_chord_partition import partition
manifest=json.loads((ROOT/'round54/cached-complete-schumann/manifest.json').read_text());out=[]
for row in manifest['pages']:
    case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=json.loads((stage/'augmented-segmentation.json').read_text());g=cv2.imread(str(case/'source.png'),0);seg,audit=extend(g,seg);u=json.loads((stage/'beam-graph.json').read_text())['unit'];start=time.time();result=read(g,seg,json.loads((case/'tokens.json').read_text()),u)
    for c in result['candidates']:c['partitions']={s:partition([a for a in c['attacks']if a['staff']==s],4,u)for s in ['1','2']}
    (ROOT/f'round55/page{row["page"]}-extended-segmentation.json').write_text(json.dumps(seg,indent=2));(ROOT/f'round55/page{row["page"]}-extended-inventory-v2.json').write_text(json.dumps(result,indent=2));out.append({'page':row['page'],'seconds':time.time()-start,'prefix':audit,'candidates':[{'staff':c['staff_indices'],'bars':[b['x']for b in c['barlines']],'issues':c['issues'],'rows':[(r['id'],r['step'],r['octave'],r['value']['type'],r['value']['dots'])for r in c['rows']],'partitions':{s:len(p)for s,p in c['partitions'].items()}}for c in result['candidates']]})
(ROOT/'round55/extended-inventory-summary-v2.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))

