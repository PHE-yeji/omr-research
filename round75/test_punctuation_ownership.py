"""A neighboring comma must not consume the Chinese glyph's unique ownership."""
import argparse
import importlib
import json
import sys
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round72'))
from source_lyric_export import characters

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module',default='source_spacing_positions');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False);m=importlib.import_module(a.module)
    rows=json.loads((ROOT/'round75/spacing-rows-v1/chishui/page-02/rows.json').read_text(encoding='utf-8'))['rows']
    row=next(r for r in rows if r['row_id']==1)
    refined=m.refine_row(row,cv2.imread(row['spacing_view']['source'],0))
    text=''.join(c['text']for c in characters(refined))
    checks=[{'name':'comma-neighbor-retains-source-xing','passed':'行'in text},
            {'name':'comma-neighbor-retains-source-yin','passed':'银'in text}]
    result={'text':text,'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2));assert result['all_passed']
