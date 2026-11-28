"""Source OCR agreement can support an unchanged low-score packed hypothesis."""
import argparse
import copy
import importlib
import json
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    folder='yingshanhong/page-01'
    rows=load(ROOT/'round75/spacing-rows-v3'/folder/'rows.json')['rows']
    row=next(r for r in rows if r['staff_index']==4)
    old4=load(ROOT/'round72/lyric-rows-v4'/folder/'rows.json')['rows']
    old5=load(ROOT/'round72/lyric-rows-v5-server'/folder/'rows.json')['rows']
    gray=cv2.imread(row['spacing_view']['source'],0)
    result=row
    if a.module:
        m=importlib.import_module(a.module);result=m.fuse_row(row,gray,old4,old5)
    char=next(c for s in result['segments']for c in s['characters']if c['text']=='呦')
    checks=[{'name':'same-source-two-view-agreement-retains-yo-for-lyric-planning','passed':char['confidence']>=.85}]
    if a.module:
        checks.append({'name':'text-identity-and-glyph-position-are-unchanged','passed':
            [(c['text'],c['box'])for s in row['segments']for c in s['characters']]==
            [(c['text'],c['box'])for s in result['segments']for c in s['characters']]})
        erased=gray.copy();erased[1880:1940,925:980]=255
        rejected=m.fuse_row(row,erased,old4,old5)
        score=next(c['confidence']for s in rejected['segments']for c in s['characters']if c['text']=='呦')
        checks.append({'name':'erased-source-ink-cannot-corroborate-character','passed':score<.85})
        contradicted=copy.deepcopy(old5)
        for r in contradicted:
            for s in r['segments']:
                for c in s['characters']:
                    if c['text']=='呦':c['text']='幼'
        rejected=m.fuse_row(row,gray,old4,contradicted)
        score=next(c['confidence']for s in rejected['segments']for c in s['characters']if c['text']=='呦')
        checks.append({'name':'other-high-score-character-is-not-silently-rewritten','passed':score<.85})
        absent=m.fuse_row(row,gray,old4,[])
        score=next(c['confidence']for s in absent['segments']for c in s['characters']if c['text']=='呦')
        checks.append({'name':'one-original-model-is-insufficient-for-corroboration','passed':score<.85})
    output={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(output,indent=2));print(json.dumps(output,indent=2));assert output['all_passed']
