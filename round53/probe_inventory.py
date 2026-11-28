import json,sys,time,cv2
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round53'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_chord_inventory import read
from source_chord_partition import partition
case=ROOT/'round52/actual-complete-schumann-v3/baseline/page-01';folder=ROOT/'round52/actual-complete-schumann-v3/page-01/page-01';seg=json.loads((folder/'augmented-segmentation.json').read_text());u=json.loads((folder/'beam-graph.json').read_text())['unit'];g=cv2.imread(str(case/'source.png'),0);tt=json.loads((case/'tokens.json').read_text());start=time.time();r=read(g,seg,tt,u)
for c in r['candidates']:
    c['partitions']={staff:partition([a for a in c['attacks']if a['staff']==staff],'4',u)for staff in['1','2']}
(ROOT/'round53/source-inventory-v1.json').write_text(json.dumps(r,indent=2));print('seconds',time.time()-start)
for c in r['candidates']:print(json.dumps({'bounds':[q['x']for q in c['barlines']],'staff':c['staff_indices'],'issues':c['issues'],'rows':[(q['id'],q['step'],q['octave'],q['value']['type'],q['value']['dots'])for q in c['rows']],'attacks':c['attacks'],'partitions':{s:len(q)for s,q in c['partitions'].items()}},indent=2))
