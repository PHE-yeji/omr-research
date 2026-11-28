"""Real-source regression: a sharp beside two touching heads belongs to G3.

The positive control is the independent double sharp at G5 on the same page.
No reference score is imported by this control.
"""
import argparse
import copy
import json
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'round71'), str(ROOT/'experimental'), str(ROOT/'rhythm'), str(ROOT/'scripts')]
ap = argparse.ArgumentParser()
ap.add_argument('--legacy', action='store_true')
ap.add_argument('--out', type=Path, required=True)
a = ap.parse_args()
a.out.mkdir(exist_ok=False)
case = ROOT/'round71/unseen-prelude-op28-4/first-whole-pdf'
stage = case/'page-01/page-01'
load = lambda p: json.loads(Path(p).read_text())
seg = load(stage/'augmented-segmentation.json')
tokens = load(case/'baseline/page-01/tokens.json')
plan = load(stage/'source.candidate.source-accidentals-audit.json')
gray = cv2.imread(str(case/'baseline/page-01/source.png'), 0)
if a.legacy:
    filtered, audit = plan, {'mode':'legacy accepted plan'}
else:
    from source_accidental_owner import filter_plan
    filtered, audit = filter_plan(gray, seg, tokens, plan)
rows = [
    {'name':'sharp_of_adjacent_touching_G3_must_not_change_F3',
     'passed':not any(c['note_ordinal']==74 for c in filtered['changes'])},
    {'name':'real_G5_double_sharp_correction_retained',
     'passed':any(c['note_ordinal']==403 and c['new_alter']==2 for c in filtered['changes'])},
]
if not a.legacy:
    carry = copy.deepcopy(plan)
    carry['changes'].append({'note_ordinal':77,'reason':'same_measure_source_accidental_state',
                             'source_explicit_note_ordinal':74})
    result, _ = filter_plan(gray, seg, tokens, carry)
    rows.append({'name':'contradicted_sign_cannot_seed_carried_alter',
                 'passed':not any(c['note_ordinal']==77 for c in result['changes'])})
record = {'tests':rows, 'all_passed':all(r['passed'] for r in rows), 'source_audit':audit,
          'reference_score_read':False}
(a.out/'results.json').write_text(json.dumps(record, indent=2))
print(json.dumps(rows, indent=2), flush=True)
assert record['all_passed']
