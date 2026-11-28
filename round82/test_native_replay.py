"""The owning writer must retain the last source chord after concurrency repair."""
import argparse
import importlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round82'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/jiewo/page-05';file=case/'source.musicxml'
if a.module:
    native=importlib.import_module(a.module);p=json.loads((ROOT/'round82/native-flags-v1/jiewo/page-05/plan.json').read_text());r=native.export(case,p,a.out/'native');file=Path(r['candidate'])
events=[e for e in analyze(file)[1]if e['part']==2 and e['measure_index']==6 and not e['rest']]
actual=[(e['step'],e['octave'],e['onset'],e['duration'],e['chord'])for e in events]
expected=[('C','4','0','1',False),('C','4','1','1',False),('E','4','1','1',True),('C','4','2','1',False),('E','4','2','1',True),('C','4','3','1',False),('E','4','3','1',True)]
checks=[{'name':'native-corrected-chord-preserves-four-quarter-attacks-and-last-dyad','passed':actual==expected}]
result={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
