"""Two compacted recognizers keep source-bound missing syllables and literal 一."""
import argparse
import copy
import importlib
import json
import sys
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round76'))
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False);checks=[]
    for w,p,rid,text in [('taohua',2,0,'一'),('chishui',4,2,'哪'),('yingshanhong',2,0,'呦'),('yingshanhong',2,1,'呦')]:
        folder=f'{w}/page-{p:02}'
        base=next(r for r in load(ROOT/'round76/source-enriched-rows-v1'/folder/'rows.json')['rows']if r['row_id']==rid)
        mobile=next(r for r in load(ROOT/'round75/spacing-rows-v1'/folder/'rows.json')['rows']if r['row_id']==rid)
        server=next(r for r in load(ROOT/'round77/server-rows-v1'/folder/'rows.json')['rows']if r['row_id']==rid)
        gray=cv2.imread(str(ROOT/'round72/pages'/folder/'source.png'),0)
        result=base
        if a.module:
            module=importlib.import_module(a.module);result=module.fuse_row(base,mobile,server,gray,a.out/f'{w}-{rid}')
        chars=[c for s in result['segments']for c in s['characters']if c['text']==text and c.get('source_glyph_proof')]
        if text=='一':chars=sorted(chars,key=lambda c:c['source_glyph_proof']['x'])[:1]
        passed=bool(chars)and all(c['confidence']>=.85 for c in chars)
        if text=='一':passed=passed and chars[0].get('source_horizontal_text_support')is not None
        checks.append({'name':f'{w}-r{rid}-source-{text}-survives-with-evidence','passed':bool(passed)})
        if a.module and w=='yingshanhong'and rid==0:
            absent=gray.copy();g=chars[0]['source_glyph_proof'];x0,y0,x1,y1=g['box'];absent[y0:y1,x0:x1]=255
            rejected=module.fuse_row(base,mobile,server,absent,a.out/'erased')
            checks.append({'name':'erased-glyph-does-not-survive-cross-view-vote','passed':not any(c['text']==text and c.get('source_glyph_proof')for s in rejected['segments']for c in s['characters'])})
    result={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2));assert result['all_passed']
