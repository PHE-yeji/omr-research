"""Both restored chord heads share exactly one source time interval."""
import argparse
import importlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round81'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/chishui/page-04';base=ROOT/'round80/final-candidates-v1/chishui/page-04/candidate.musicxml';file=base
if a.module:file=Path(importlib.import_module(a.module).export(case,base,a.out/'export')['candidate'])
events=[e for e in analyze(file)[1]if e['part']==3 and e['measure_index']==1 and e['voice']=='1'and e['onset']=='3/4']
actual=[(e['step'],e['octave'],e['duration'],e['chord'])for e in events]
checks=[{'name':'two-head-chord-has-shared-onset-and-one-rhythm-slot','passed':actual==[('A','4','1/4',False),('C','5','1/4',True)]},
    {'name':'all-existing-lyrics-preserved','passed':[ET.tostring(l)for l in ET.parse(base).getroot().iter('lyric')]==[ET.tostring(l)for l in ET.parse(file).getroot().iter('lyric')]}]
r={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['all_passed']
