import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round18'),str(ROOT/'rhythm')]
from source_subbeams import discover
folder=ROOT/'round17/op27-full-entry';gray=cv2.imread(str(folder/'baseline/page-04/source.png'),0);g=json.loads((folder/'page-04/beam-graph.json').read_text());r=discover(gray,g)
(ROOT/'round18/subbeam-probes.json').write_text(json.dumps(r,indent=2))
for b in r['groups']:
    if b['parent_beam_id']not in [5,14,20,22,39,41,45,47]:continue
    dd=[d for d in r['digits']if d['beam_id']==b['id']]
    print(b['parent_beam_id'],b['source_attack_indices'],b['actual_counts'],b['slope'],[(d['classification']['value'],d['classification']['proposed_value'],d['box'])for d in dd])
