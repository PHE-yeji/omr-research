"""An actual omitted quarter needs complete source proof, not a reference count."""
import argparse
import copy
import importlib
import json
import sys
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    case=ROOT/'round73/copisteria-first-v1/jiewo/page-06'
    base=ROOT/'round77/final-candidates-v2/jiewo/page-06/candidate.musicxml'
    result={'proposals':[]}
    if a.module:
        m=importlib.import_module(a.module);result=m.plan(case,base)
    matches=[p for p in result['proposals']if p['part']==4 and p['measure']==1 and p['onset']=='1'and p['pitch']=={'step':'C','alter':-1,'octave':3}and p['duration']=='1']
    checks=[{'name':'missing-source-cflat3-quarter-fills-one-quarter-forward-gap','passed':len(matches)==1}]
    if a.module:
        gray=cv2.imread(str(case/'source.png'),0)
        erased=gray.copy();erased[965:983,564:587]=255
        p=m.plan(case,base,gray=erased)
        checks.append({'name':'erased-source-head-cannot-be-added','passed':not p['proposals']})
        erased=gray.copy();erased[925:965,581:590]=255
        p=m.plan(case,base,gray=erased)
        checks.append({'name':'broken-source-stem-cannot-establish-quarter','passed':not p['proposals']})
        seg=json.loads((ROOT/'round72/homr-first-v1/jiewo/page-06/segmentation.json').read_text())
        duplicate=copy.deepcopy(seg);duplicate['heads'].append(copy.deepcopy(seg['heads'][189]))
        p=m.plan(case,base,segmentation=duplicate)
        checks.append({'name':'two-independent-head-owners-make-recovery-ambiguous','passed':not p['proposals']})
    r={'checks':checks,'all_passed':all(c['passed']for c in checks),'proposals':result['proposals']}
    (a.out/'results.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in r.items()if k!='proposals'},indent=2));assert r['all_passed']
