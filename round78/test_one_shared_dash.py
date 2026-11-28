"""One literal 一 source glyph must not create a second dash punctuation token."""
import argparse
import importlib
import json
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    row=json.loads((ROOT/'round78/tight-rows-v1/chishui/page-05/rows.json').read_text(encoding='utf-8'))['rows'][0]
    gray=cv2.imread(str(ROOT/'round72/pages/chishui/page-05/source.png'),0);result=row
    if a.module:
        m=importlib.import_module(a.module);result=m.clean(row,gray)
    checks=[{'name':'same-actual-one-glyph-is-not-also-a-punctuation-dash','passed':not any(c['text']=='—'for s in result['segments']for c in s['characters'])}]
    if a.module:
        changed=gray.copy();changed[305:307,1025:1027]=20
        result=m.clean(row,changed)
        checks.append({'name':'separate-original-extra-stroke-keeps-punctuation-ambiguity','passed':any(c['text']=='—'for s in result['segments']for c in s['characters'])})
    d={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(d,indent=2));print(json.dumps(d,indent=2));assert d['all_passed']
