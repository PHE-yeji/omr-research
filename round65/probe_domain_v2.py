import json
import sys
from pathlib import Path

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
O = R / 'round65'
sys.path[:0] = [str(O), str(R / 'experimental'), str(R / 'rhythm'), str(R / 'scripts')]
from source_symbol_owned_hollow_cluster_v2 import read
from source_staff_grid_prefix import extend
from octave_lines import staff_lines

load = lambda p: json.loads(Path(p).read_text())
manifest = load(R / 'round64/actual-complete-satie/manifest.json')
rows = []
for row in manifest['pages']:
    case = Path(row['case'])
    stage = Path(row['candidate_before_complete_lane']).parent
    g = cv2.imread(str(case / 'source.png'), 0)
    seg, _ = extend(g, load(stage / 'augmented-segmentation.json'))
    u = load(stage / 'beam-graph.json')['unit']
    for region in seg['mask_core_recovery']['removed_invalid_heads']:
        head = region['head']
        si = min(range(len(seg['staffs'])), key=lambda i: abs(np.mean(staff_lines(seg['staffs'][i], head['center'][0])) - head['center'][1]))
        proof = read(g, head, seg['staffs'][si], u)
        rows.append({'page': row['page'], 'kind': 'removed', 'id': region['old_id'], 'proof': proof})
    if row['page'] == 2:
        for hid, head in enumerate(seg['heads']):
            si = min(range(len(seg['staffs'])), key=lambda i: abs(np.mean(staff_lines(seg['staffs'][i], head['center'][0])) - head['center'][1]))
            proof = read(g, head, seg['staffs'][si], u)
            rows.append({'page': row['page'], 'kind': 'retained', 'id': hid, 'head': head, 'proof': proof})
(O / 'domain-probe-v2.json').write_text(json.dumps(rows, indent=2))
print(json.dumps([{'page': q['page'], 'kind': q['kind'], 'id': q['id'], 'accepted': q['proof']['accepted'], 'reason': q['proof'].get('reason'), 'bodies': [b['head'] for b in q['proof'].get('bodies', [])], 'external_owners': len(q['proof'].get('external_white_component_owners', []))} for q in rows], indent=2))
