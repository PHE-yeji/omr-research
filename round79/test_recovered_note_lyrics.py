"""A recovered vocal attack owns its unique source syllable, not a duplicate."""
import argparse
import importlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round79'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
file=ROOT/'round79/beam-candidates-v1/chishui/page-06/candidate.musicxml'
if a.module:file=Path(importlib.import_module(a.module).export('chishui',6,a.out/'export')['candidate'])
notes=list(ET.parse(file).getroot().iter('note'));events=analyze(file)[1]
def text(mi,on):return [''.join(l.findtext('text','')for l in n.findall('lyric'))for n,e in zip(notes,events)if e['part']==1 and e['measure_index']==mi and e['onset']==on]
checks=[{'name':'source-jiang-owned-by-recovered-a4-at-three-quarters','passed':text(2,'3/4')==['江']},
    {'name':'unprinted-syllable-not-duplicated-on-slurred-note','passed':text(8,'3/4')==['']}]
r={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['all_passed']
