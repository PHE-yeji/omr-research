"""A restored chord provides one lyric anchor with an actual source identity."""
import argparse
import importlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round82'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/jiewo/page-05';file=ROOT/'round82/music-candidates-v1/jiewo/page-05/candidate.musicxml';rows=ROOT/'round78/tight-rows-v2/jiewo/page-05/rows.json'
result=importlib.import_module(a.module).plan(case,file,rows)if a.module else{'proposals':[]};events=analyze(file)[1]
matches=[p for p in result['proposals']if p['text']=='而'and events[p['note_ordinal_with_rests']]['part']==2 and events[p['note_ordinal_with_rests']]['measure_index']==6]
checks=[{'name':'source-er-character-owns-restored-quarter-chord-root-at-onset3','passed':len(matches)==1 and events[matches[0]['note_ordinal_with_rests']]['onset']=='3'and not events[matches[0]['note_ordinal_with_rests']]['chord']}]
r={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['all_passed']
