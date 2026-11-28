"""Real four-stem beam across a barline; erased ink cannot pass."""
import argparse
import copy
import json
import sys
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_continuous_stacks import read
ap=argparse.ArgumentParser();ap.add_argument('--legacy',action='store_true')
ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
d=json.loads((ROOT/'round74/beam-local-probe-v1.json').read_text())
beam=d['beams'][2]['beam'];unit=d['unit']
gray=cv2.imread(str(ROOT/'round74/beam-local-source.png'),0)
if a.legacy:
    proof=read(gray,beam,unit)
else:
    from source_stem_contacts import refine
    corrected=refine(gray,beam,unit)
    proof=None if corrected is None else read(gray,corrected['beam'],unit)
checks=[{'name':'all-four-source-contacts-prove-one-continuous-rail',
    'passed':proof is not None and proof['count']==1 and len(proof['actual_contacts'])==4}]
if not a.legacy:
    erased=gray.copy();erased[145:205,419:427]=255
    q=refine(erased,beam,unit)
    checks.append({'name':'erased-vertical-stem-breaks-proof','passed':q is None})
    erased=gray.copy();erased[182:203,380:390]=255
    q=refine(erased,beam,unit)
    q=None if q is None else read(erased,q['beam'],unit)
    checks.append({'name':'erased-between-stem-rail-breaks-proof','passed':q is None})
    (a.out/'contact-proof.json').write_text(json.dumps(corrected,indent=2))
result={'checks':checks,'all_passed':all(c['passed']for c in checks),
        'source_reference_used_for_clock':False}
(a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
assert result['all_passed']
