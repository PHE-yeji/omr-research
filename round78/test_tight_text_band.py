"""Neighboring notation and crop padding cannot absorb baseline lyric glyphs."""
import argparse
import importlib
import json
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False);checks=[]
    for w,p,rid in [('chishui',5,0),('jiewo',6,0)]:
        row=next(r for r in load(ROOT/f'round77/cross-view-rows-v2/{w}/page-{p:02}/rows.json')['rows']if r['row_id']==rid)
        gray=cv2.imread(str(ROOT/f'round72/pages/{w}/page-{p:02}/source.png'),0)
        revised=row
        if a.module:
            m=importlib.import_module(a.module);revised=m.refine(gray,row,a.out/w)
        ones=[c for s in revised['segments']for c in s['characters']if c['text']=='一'and c.get('source_horizontal_text_support')]
        checks.append({'name':w+'-printed-one-has-source-band-and-text-support','passed':bool(ones)})
        if w=='chishui':checks.append({'name':'na-is-no-longer-swallowed-by-adjacent-notation','passed':any(c['text']=='哪'and c.get('source_glyph_proof')for s in revised['segments']for c in s['characters'])})
    d={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(d,indent=2));print(json.dumps(d,indent=2));assert d['all_passed']
