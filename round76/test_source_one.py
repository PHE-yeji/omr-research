"""A literal 一 needs corroborating text and typography, not just a horizontal line."""
import argparse
import copy
import importlib
import json
import sys
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round75'))
from source_spacing_positions import glyph_groups
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    rows=load(ROOT/'round76/repeated-glyph-rows-v1/jiewo/page-10/rows.json')['rows']
    row=next(r for r in rows if r['row_id']==0)
    char=next(c for s in row['segments']for c in s['characters']if c['text']=='一')
    other=load(ROOT/'round72/lyric-rows-v5-server/jiewo/page-10/rows.json')['rows']
    gray=cv2.imread(row['spacing_view']['source'],0)
    decision=None
    if a.module:
        m=importlib.import_module(a.module);decision=m.classify(row,char,gray,other)
    checks=[{'name':'real-literal-one-has-two-decoder-and-typographic-support','passed':decision is not None}]
    if a.module:
        disagree=copy.deepcopy(other)
        for rr in disagree:
            for s in rr['segments']:
                for c in s['characters']:
                    if c['text']=='一':c['text']='—'
        checks.append({'name':'second-decoder-dash-is-not-rewritten-as-one','passed':m.classify(row,char,gray,disagree)is None})
        checks.append({'name':'missing-second-decoder-keeps-stroke-unresolved','passed':m.classify(row,char,gray,[])is None})
        erased=gray.copy();erased[350:397,2020:2060]=255
        checks.append({'name':'erased-original-one-cannot-be-certified','passed':m.classify(row,char,erased,other)is None})
        # Regenerate honest ink provenance for a baseline underscore and a wide
        # dash; test typography rather than a stale-box rejection.
        for name,y,width in [('low-underscore',384,28),('wide-middle-dash',369,42)]:
            modified=gray.copy();modified[350:397,2010:2070]=255
            modified[y:y+3,2024:2024+width]=20
            candidates=[g for g in glyph_groups(modified,row)if abs(g['x']-2038)<20]
            assert len(candidates)==1
            g=candidates[0];testchar=copy.deepcopy(char);x0,y0,x1,y1=g['box']
            testchar['box']=[[x0,y0],[x1,y0],[x1,y1],[x0,y1]];testchar['source_glyph_proof']=g
            checks.append({'name':name+'-does-not-pass-as-a-literal-one','passed':m.classify(row,testchar,modified,other)is None})
    result={'checks':checks,'all_passed':all(c['passed']for c in checks),'decision':decision}
    (a.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k!='decision'},indent=2));assert result['all_passed']
