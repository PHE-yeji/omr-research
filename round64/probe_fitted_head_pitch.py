"""Compare seed and positively fitted head coordinates without XML edits."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
O = R / 'round64'
sys.path[:0] = [str(R / 'experimental'), str(R / 'rhythm'), str(R / 'scripts')]
from source_consensus_staff_shapes import read as shapes
from source_consensus_ruler_pitch import read as pitch
from source_small_clef_context import build as clefs, at
from source_staff_grid_prefix import extend
from octave_lines import staff_lines
from source_document_ties import sha

load = lambda p: json.loads(Path(p).read_text())
row = load(R / 'round63/actual-complete-satie/manifest.json')['pages'][1]
case = Path(row['case'])
stage = Path(row['candidate_before_complete_lane']).parent
g = cv2.imread(str(case / 'source.png'), 0)
seg, _ = extend(g, load(stage / 'augmented-segmentation.json'))
u = load(stage / 'beam-graph.json')['unit']
ctx = clefs(g, seg, load(case / 'tokens.json'))
candidate_hash = sha(row['candidate'])
rows = []
for hid, head in enumerate(seg['heads']):
    x, y = head['center']
    si = min(range(len(seg['staffs'])), key=lambda i: abs(np.mean(staff_lines(seg['staffs'][i], x)) - y))
    staff = seg['staffs'][si]
    context = at(ctx, si, x)
    if context is None:
        continue
    fits = [p for p in shapes(g, head, staff, u) if p['accepted']]
    if len(fits) != 1:
        continue
    shape = fits[0]
    fitted = {'center': shape['center'], 'size': shape['size']}
    original = pitch(g, head, staff, context[0], u, shape)
    actual = pitch(g, fitted, staff, context[0], u, shape)
    name = lambda p: None if p is None else 'CDEFGAB'[p['index'] % 7] + str(p['index'] // 7)
    rows.append({'head_id': hid, 'staff_index': si, 'original_head': head,
                 'fitted_head': fitted, 'kind': shape['kind'], 'font': shape['font'],
                 'displacement_units': (np.array(fitted['center']) - head['center']).tolist(),
                 'original_pitch': name(original), 'fitted_pitch': name(actual),
                 'original_pitch_proof': original, 'fitted_pitch_proof': actual,
                 'independent_fitted_head_is_required_before_using_its_coordinate': True})
    rows[-1]['displacement_units'] = [v / u for v in rows[-1]['displacement_units']]

out = {'source_sha256': sha(case / 'source.png'), 'candidate_sha256_unchanged': candidate_hash,
       'rows': rows, 'different_pitch_coordinate_cases': [q for q in rows if q['original_pitch'] != q['fitted_pitch']],
       'reference_not_read': True, 'no_candidate_or_owning_input_changed': True,
       'this_does_not_establish_an_existing_note_bijection_or_safe_pitch_correction': True}
assert sha(row['candidate']) == candidate_hash
(O / 'fitted-head-pitch-research.json').write_text(json.dumps(out, indent=2))
print(json.dumps([{k: q[k] for k in ['head_id', 'staff_index', 'original_head', 'fitted_head', 'displacement_units', 'original_pitch', 'fitted_pitch']} for q in out['different_pitch_coordinate_cases']], indent=2))
