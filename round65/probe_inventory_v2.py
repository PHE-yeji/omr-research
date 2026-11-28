import json
import sys
from pathlib import Path

import cv2

R = Path(__file__).resolve().parents[1]
O = R / 'round65'
sys.path[:0] = [str(O), str(R / 'experimental'), str(R / 'rhythm'), str(R / 'scripts')]
from source_symbol_owned_role_inventory_v2 import read
from source_staff_grid_prefix import extend

load = lambda p: json.loads(Path(p).read_text())
rows = []
for row in load(R / 'round64/actual-complete-satie/manifest.json')['pages']:
    case = Path(row['case'])
    stage = Path(row['candidate_before_complete_lane']).parent
    g = cv2.imread(str(case / 'source.png'), 0)
    seg, _ = extend(g, load(stage / 'augmented-segmentation.json'))
    u = load(stage / 'beam-graph.json')['unit']
    p = read(g, seg, load(case / 'tokens.json'), u, search_points=[q['head']['center'] for q in seg['mask_core_recovery']['removed_invalid_heads']])
    (O / f'page{row["page"]}-inventory-v2.json').write_text(json.dumps(p, indent=2))
    rows.append({'page': row['page'], 'candidates': [{'barlines': c['barlines'], 'heads': [(r['id'], r['staff'], r['step'], r['octave']) for r in c['rows']], 'issues': c['issues']} for c in p['candidates']]})
print(json.dumps(rows, indent=2))
