"""Coincident chord members constitute one lyric attack, not competing notes."""
import argparse
import importlib
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round73'),str(ROOT/'round72'),str(ROOT/'round73/copisteria-source/src')]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module',default='copisteria_lyrics');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False);m=importlib.import_module(a.module)
    case=ROOT/'round73/copisteria-first-v1/chishui/page-02'
    p=m.plan(case,ROOT/'round74/source-pitch-candidates-v1/chishui/page-02/candidate.musicxml',ROOT/'round75/spacing-rows-v3/chishui/page-02/rows.json')
    rr=[r for r in p['proposals']if r['source_row_id']==1]
    expected={'山':87,'难':94,'行，':102,'如':105,'火，':109}
    # Ignore punctuation in this source-to-attack test.
    cjk=lambda s:''.join(c for c in s if '\u4e00'<=c<='\u9fff')
    actual={cjk(r['text']):r['note_ordinal_with_rests']for r in rr}
    checks=[{'name':f'source-{cjk(text)}-binds-once-to-owning-chord-root','passed':actual.get(cjk(text))==ordinal}for text,ordinal in expected.items()]
    if a.module!='copisteria_lyrics':
        guard=m.guard_controls();checks.extend(guard)
    result={'checks':checks,'all_passed':all(c['passed']for c in checks),'proposals':rr}
    (a.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k!='proposals'},ensure_ascii=False,indent=2));assert result['all_passed']
