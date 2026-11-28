import json
import sys
from pathlib import Path

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
O = R / 'round65/domain-controls-v2'
O.mkdir(exist_ok=False)
sys.path[:0] = [str(R / 'round65'), str(R / 'experimental'), str(R / 'rhythm'), str(R / 'scripts')]
import source_symbol_owned_hollow_cluster_v2 as prototype
from source_hollow_cluster_recovery import read as old_read
assert Path(prototype.__file__).resolve().parent == R / 'round65'

load = lambda p: json.loads(Path(p).read_text())
manifest = load(R / 'round64/actual-complete-satie/manifest.json')
row = manifest['pages'][1]
case = Path(row['case'])
stage = Path(row['candidate_before_complete_lane']).parent
g = cv2.imread(str(case / 'source.png'), 0)
seg = load(stage / 'augmented-segmentation.json')
u = load(stage / 'beam-graph.json')['unit']
blob = seg['mask_core_recovery']['removed_invalid_heads'][0]['head']
staff = seg['staffs'][0]
read = prototype.read
p = read(g, blob, staff, u)
records = []

def check(name, ok, proof=None):
    records.append({'name': name, 'passed': bool(ok), 'reason': proof.get('reason') if proof else None})
    (O / 'progress.json').write_text(json.dumps(records, indent=2))
    print(records[-1], flush=True)
    assert ok, name

def run(name, im, accept=False):
    cv2.imwrite(str(O / (name + '.png')), im)
    q = read(im, blob, staff, u)
    (O / (name + '.json')).write_text(json.dumps(q, indent=2))
    check(name, q['accepted'] == accept, q)
    return q

check('old_reader_refuses_external_hole', not old_read(g, blob, staff, u)['accepted'])
check('three_positive_heads_with_one_external_natural_owner', p['accepted'] and len(p['bodies']) == 3 and len(p['external_white_component_owners']) == 1, p)
check('persisted_proof_exact', json.loads(json.dumps(p)) == p)
owner = p['external_white_component_owners'][0]
check('whole_positive_owner_is_disjoint_and_contains_whole_hole', prototype.contained(owner['hole']['box'], owner['positive_source_symbol']['box']) and prototype.disjoint(owner['positive_source_symbol']['box'], p['source_ink_audit']['box']))

for i, body in enumerate(p['bodies']):
    x, y = body['head']['center']
    w, h = body['head']['size']
    im = g.copy()
    cv2.rectangle(im, (round(x-w/2-1), round(y-h/2-1)), (round(x+w/2+1), round(y+h/2+1)), 255, -1)
    run(f'erased_actual_head_{i}', im)
    im = g.copy()
    cv2.ellipse(im, (x, y), (5, 4), -20, 0, 360, 0, -1)
    run(f'filled_actual_hollow_{i}', im)

x, y, w, h = owner['positive_source_symbol']['box']
erased = g.copy()
erased[y:y+h, x:x+w] = 255
q = run('external_natural_erased_no_cached_owner', erased, True)
check('erased_sign_has_no_retained_owner', not q['external_white_component_owners'])

im = erased.copy()
cv2.rectangle(im, (792, 510), (802, 525), 0, 1)
run('unknown_external_closed_shape_veto', im)

im = erased.copy()
im[y:y+h, x+7:x+7+w] = np.minimum(im[y:y+h, x+7:x+7+w], g[y:y+h, x:x+w])
run('natural_overlapping_head_claim_veto', im)

im = g.copy()
cv2.rectangle(im, (805, 506), (809, 511), 0, -1)
run('new_unowned_actual_ink_inside_claim_veto', im)

im = g.copy()
sx = round(p['actual_shared_stem']['x'])
free = p['actual_shared_stem']['free_y']
hy = min(b['head']['center'][1] for b in p['bodies'])
mid = round((hy+free)/2)
cv2.rectangle(im, (sx-3, mid-5), (sx+3, mid+5), 255, -1)
run('cut_shared_actual_stem_veto', im)

check('prototype_only_no_inference_reference', p['expected_pitch_or_count_used'] is False and p['reference_used'] is False)
(O / 'results.json').write_text(json.dumps({'all_passed': True, 'passed': len(records), 'records': records}, indent=2))
