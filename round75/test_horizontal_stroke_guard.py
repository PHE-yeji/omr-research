"""A source horizontal stroke does not establish Chinese 一 versus melisma."""
import argparse
import importlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    if a.module:
        m=importlib.import_module(a.module);d=m.export('jiewo',10,a.out/'candidate')
    else:
        d=json.loads((ROOT/'round75/lyric-additions-v1/jiewo/page-10/audit.json').read_text(encoding='utf-8'))
    narrow=lambda r:r['source_glyph_proof']['height']/r['source_glyph_proof']['width']<.25
    checks=[{'name':'horizontal-source-does-not-auto-certify-a-sung-character','passed':not any(narrow(r)for r in d['additions'])},
        {'name':'actual-one-is-retained-as-an-explicit-source-review-candidate','passed':any(r['text']=='一'and r['note_ordinal_with_rests']==9 for r in d.get('horizontal_stroke_review',[]))}]
    result={'checks':checks,'all_passed':all(r['passed']for r in checks)}
    (a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
