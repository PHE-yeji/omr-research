"""Vacant changed vocal attacks may use corroborating original-glyph OCR."""
import argparse
import importlib
import json
import sys
import cv2
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round82'),str(ROOT/'round77'),str(ROOT/'round76'),str(ROOT/'round75'),str(ROOT/'round72'),str(ROOT/'scripts')]
from source_lyric_characters import characters
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
file=ROOT/'round78/tight-rows-v2/jiewo/page-05/rows.json';data=json.loads(file.read_text())
if a.module:data=importlib.import_module(a.module).refine('jiewo',5,a.out/'rows')
row=next(r for r in data['rows']if r['staff_index']==7);chars=characters(row)
checks=[{'name':'source-bu-reread-at-newly-concurrent-quarter-column','passed':any(c['text']=='不'and 570<c['x']<600 and c['confidence']>=.9 for c in chars)},
    {'name':'low-score-yan-corroborated-by-isolated-original-glyph','passed':any(c['text']=='言'and 670<c['x']<695 and c['confidence']>=.9 and c.get('source_isolated_support')for c in chars)}]
if a.module:
    gray=cv2.imread(str(ROOT/'round72/pages/jiewo/page-05/source.png'),0)
    c=next(c for c in chars if c['text']=='不'and 570<c['x']<600);g=c['source_glyph_proof'];x0,y0,x1,y1=g['box'];gray[y0:y1,x0:x1]=255
    erased=importlib.import_module(a.module).refine('jiewo',5,a.out/'erased-source-glyph',gray=gray)
    rr=next(r for r in erased['rows']if r['staff_index']==7)
    checks.append({'name':'erased-original-source-glyph-does-not-reappear-from-phrase','passed':not any(c['text']=='不'and 570<c['x']<600 for c in characters(rr))})
r={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['all_passed']
