"""A clearly printed source syllable is retained on a tie-stop note."""
import argparse
import importlib
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round76'),str(ROOT/'round75'),str(ROOT/'round73'),str(ROOT/'round72'),str(ROOT/'round73/copisteria-source/src')]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module',default='copisteria_lyrics_source_hypotheses');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False);m=importlib.import_module(a.module)
    case=ROOT/'round73/copisteria-first-v1/jiewo/page-05'
    pitch=ROOT/'round74/source-pitch-candidates-v1/jiewo/page-05/candidate.musicxml'
    rows=ROOT/'round76/source-enriched-rows-v1/jiewo/page-05/rows.json'
    p=m.plan(case,pitch,rows)
    rr=[r for r in p['proposals']if r['text']=='最'and r['source_row_id']==2 and r['note_ordinal_with_rests']==59]
    checks=[{'name':'printed-repeated-zui-retains-owning-tied-note-slot','passed':len(rr)==1}]
    result={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
