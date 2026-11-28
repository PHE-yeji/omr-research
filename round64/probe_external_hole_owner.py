"""Read-only test of an external white-hole owner; never changes a candidate."""
import json
import sys
from pathlib import Path

import cv2

R = Path(__file__).resolve().parents[1]
O = R / 'round64'
sys.path[:0] = [str(R / 'experimental'), str(R / 'rhythm'), str(R / 'scripts')]
from source_document_ties import sha
from source_legacy_accidental_shapes import candidates

load = lambda p: json.loads(Path(p).read_text())
manifest = load(R / 'round63/actual-complete-satie/manifest.json')
page = manifest['pages'][1]
case = Path(page['case'])
stage = Path(page['candidate_before_complete_lane']).parent
g = cv2.imread(str(case / 'source.png'), 0)
u = load(stage / 'beam-graph.json')['unit']
trace = load(O / 'last-cluster-execution.json')
d = trace['locals']
hole = d['hole']
audit = [d['left'], d['top'], d['right'] - d['left'], d['bottom'] - d['top']]
unique = {}
for body in d['bodies']:
    for sign in candidates(g, body['head']['center'], u):
        classification = sign['classification']
        if classification['distance'] < .6 and classification['margin'] > .6:
            unique[tuple(sign['box'])] = sign

def contained(inner, outer):
    x, y, w, h = inner
    a, b, ww, hh = outer
    return a <= x and b <= y and x + w <= a + ww and y + h <= b + hh

def disjoint(a, b):
    return a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0] or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1]

owners = [q for q in unique.values() if contained(hole['box'], q['box']) and disjoint(q['box'], audit)]
source_hash = sha(case / 'source.png')
candidate_hash = sha(page['candidate'])
out = {
    'source_image_sha256': source_hash,
    'unchanged_candidate_sha256': candidate_hash,
    'owning_reader_still_refuses': not trace['proof']['accepted'],
    'external_hole_box': hole['box'],
    'ink_claim_box': audit,
    'positive_full_symbol_owners': owners,
    'unique_positive_external_owner': len(owners) == 1,
    'all_owner_boxes_disjoint_from_actual_ink_claim': all(disjoint(q['box'], audit) for q in owners),
    'hole_boxes_fully_contained_in_owner_boxes': all(contained(hole['box'], q['box']) for q in owners),
    'this_is_geometry_research_not_an_implemented_exclusion': True,
    'no_reference_read_or_candidate_rewritten': True,
    'future_negative_controls_required': [
        'external unclassified closed blob must still veto',
        'positive natural overlapping actual claim must still veto',
        'erased or changed sign must not retain prior cached ownership',
        'extra actual ink inside the claim must still veto',
        'source symbol ownership must not silently change retained pitches',
    ],
}
assert len(owners) == 1 and owners[0]['classification']['kind'] == 'natural'
assert sha(case / 'source.png') == source_hash and sha(page['candidate']) == candidate_hash
(O / 'external-hole-owner-research.json').write_text(json.dumps(out, indent=2))
print(json.dumps({k: v for k, v in out.items() if k != 'positive_full_symbol_owners'}, indent=2))
