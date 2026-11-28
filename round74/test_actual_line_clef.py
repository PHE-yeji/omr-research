"""A local clef must use measured ink lines, not a drifting segmentation mask."""
import argparse
import json
import sys
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
ap=argparse.ArgumentParser();ap.add_argument('--legacy',action='store_true')
ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
if a.legacy:from source_small_clef_context import read
else:from source_actual_line_clef import read
rows=json.loads((ROOT/'round74/clef-rejection-probe-v1.json').read_text())
seg=json.loads((ROOT/'round72/homr-first-v1/jiewo/page-04/segmentation.json').read_text())
gray=cv2.imread(str(ROOT/'round72/pages/jiewo/page-04/source.png'),0);checks=[];proofs=[]
for r in rows:
    expected=('G',2)if r['staff']in [4,10]else('F',4)
    p=read(gray,seg['staffs'][r['staff']],r['point']);proofs.append(p)
    checks.append({'name':f'actual-source-clef-staff-{r["staff"]}',
                   'expected':expected,'observed':[p.get('sign'),p.get('line')],
                   'passed':p.get('accepted',False)and(p['sign'],p['line'])==expected})
if not a.legacy:
    erased=gray.copy();erased[1170:1320,250:315]=255
    p=read(erased,seg['staffs'][4],rows[0]['point'])
    checks.append({'name':'erased-clef-does-not-inherit-decoder-sign','passed':not p.get('accepted')})
result={'checks':checks,'all_passed':all(c['passed']for c in checks)}
(a.out/'results.json').write_text(json.dumps(result,indent=2))
(a.out/'proofs.json').write_text(json.dumps(proofs,indent=2))
print(json.dumps(result,indent=2));assert result['all_passed']
