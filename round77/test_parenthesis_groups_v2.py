"""Paired curved bracket ink must not swallow a real Chinese source glyph."""
import argparse
import importlib
import json
import sys
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round75'))
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module',default='source_spacing_positions');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False);m=importlib.import_module(a.module)
    row=next(r for r in load(ROOT/'round76/source-enriched-rows-v1/chishui/page-04/rows.json')['rows']if r['row_id']==2)
    gray=cv2.imread(str(ROOT/'round72/pages/chishui/page-04/source.png'),0)
    groups=m.glyph_groups(gray,row)
    found=[g for g in groups if g['box'][0]==550 and g['box'][2]==588]
    checks=[{'name':'literal-na-survives-without-neighboring-parentheses','passed':len(found)==1}]
    if a.module!='source_spacing_positions':
        synthetic=np.full((80,220),255,np.uint8)
        for x in [30,40,50]:synthetic[20:60,x:x+5]=0
        for y in [20,55]:synthetic[y:y+5,110:150]=0
        synthetic[20:60,110:115]=0;synthetic[20:60,145:150]=0
        r={'box':[0,10,220,70],'top':20,'bottom':60}
        g=m.glyph_groups(synthetic,r)
        checks.append({'name':'straight-thin-strokes-are-not-deleted-as-parentheses','passed':sum(v['ink_pixels']for v in g)==int(np.sum(synthetic[20:60]<150))})
        erased=gray.copy();erased[1190:1235,548:591]=255
        checks.append({'name':'erased-inner-glyph-is-not-reconstructed-from-brackets','passed':not any(g['box'][0]>=548 and g['box'][2]<=591 for g in m.glyph_groups(erased,row))})
    result={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
