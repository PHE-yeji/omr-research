"""A decoded dash in an entirely white source region has no printed owner."""
import argparse
import importlib
import json
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    row=json.loads((ROOT/'round77/cross-view-rows-v1/chishui/page-03/rows.json').read_text(encoding='utf-8'))['rows'][0]
    gray=cv2.imread(str(ROOT/'round72/pages/chishui/page-03/source.png'),0);result=row
    if a.module:
        m=importlib.import_module(a.module);result=m.clean(row,gray)
    checks=[{'name':'phantom-dash-after-literal-one-is-not-appended','passed':not any(c['text']=='—'for s in result['segments']for c in s['characters'])}]
    if a.module:
        modified=gray.copy();modified[325:327,1410:1440]=80
        retained=m.clean(row,modified)
        checks.append({'name':'actual-nonwhite-source-stroke-is-retained-for-review','passed':any(c['text']=='—'for s in retained['segments']for c in s['characters'])})
    output={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(output,indent=2));print(json.dumps(output,indent=2));assert output['all_passed']
