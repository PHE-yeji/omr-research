"""Inverse bbox midpoints must not put a syllable in removed whitespace."""
import argparse
import copy
import importlib
import json
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    row=json.loads((ROOT/'round75/spacing-controls-v3/jiewo/row.json').read_text(encoding='utf-8'))
    if a.module:
        module=importlib.import_module(a.module)
        row=module.refine_row(row,cv2.imread(row['spacing_view']['source'],0))
    chars=[c for s in row['segments']for c in s['characters']]
    matches=[c for c in chars if c['text']=='借']
    valid=lambda c:1710<=sum(q[0]for q in c['box'])/4<=1785 and max(q[0]for q in c['box'])-min(q[0]for q in c['box'])<70
    checks=[{'name':'borrow-syllable-keeps-its-real-source-glyph','passed':len(matches)==1 and valid(matches[0])}]
    if a.module:
        gray=cv2.imread(row['spacing_view']['source'],0)
        gray[350:397,1700:1805]=255
        erased=module.refine_row(json.loads((ROOT/'round75/spacing-controls-v3/jiewo/row.json').read_text(encoding='utf-8')),gray)
        checks.append({'name':'erased-glyph-cannot-own-recognized-borrow','passed':not any(c['text']=='借'for s in erased['segments']for c in s['characters'])})
    result={'checks':checks,'all_passed':all(r['passed']for r in checks)}
    (a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
