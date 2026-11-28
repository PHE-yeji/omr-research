import json
import sys
from pathlib import Path

import cv2

R = Path(__file__).resolve().parents[1]
O = R / 'round65'
sys.path[:0] = [str(O), str(R / 'experimental'), str(R / 'rhythm'), str(R / 'scripts')]
from source_symbol_owned_hollow_cluster import read

load = lambda p: json.loads(Path(p).read_text())
row = load(R / 'round64/actual-complete-satie/manifest.json')['pages'][1]
case = Path(row['case'])
stage = Path(row['candidate_before_complete_lane']).parent
g = cv2.imread(str(case / 'source.png'), 0)
seg = load(stage / 'augmented-segmentation.json')
u = load(stage / 'beam-graph.json')['unit']
results = []
for hid in [12, 14]:
    last = {}
    def trace(frame, event, arg):
        if frame.f_code == read.__code__ and event == 'return':
            for k in ['holes', 'bodies', 'xs', 'ys', 'x', 'y', 'h', 'w']:
                last[k] = frame.f_locals.get(k)
        return trace
    sys.settrace(trace)
    try:
        proof = read(g, seg['heads'][hid], seg['staffs'][0], u)
    finally:
        sys.settrace(None)
    results.append({'head_id': hid, 'proof': proof, 'locals': last})
(O / 'retained-cluster-trace.json').write_text(json.dumps(results, indent=2))
print(json.dumps([{'head_id': r['head_id'], 'proof': r['proof'], 'head': seg['heads'][r['head_id']], 'bodies': [b['head'] for b in r['locals']['bodies']], 'holes': [{'box': h['box'], 'center': h['center'], 'fitcount': len(h['fits'])} for h in r['locals']['holes']]} for r in results], indent=2))
