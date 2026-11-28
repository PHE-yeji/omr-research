"""The recovered written E#3 must retain its explicit printed accidental."""
import argparse
import importlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round80'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/yingshanhong/page-04';base=ROOT/'round79/final-candidates-v2/yingshanhong/page-04/candidate.musicxml';file=base
if a.module:file=Path(importlib.import_module(a.module).export(case,base,a.out/'export')['candidate'])
nodes=list(ET.parse(file).getroot().iter('note'));events=analyze(file)[1]
matches=[n for n,e in zip(nodes,events)if(e['part'],e['measure_index'],e['onset'],e['step'],e['octave'],e['alter'],e['duration'])==(2,15,'3/4','E','3','1','1/4')]
checks=[{'name':'source-sharp-sixteenth-exported-and-sharp-printed','passed':len(matches)==1 and matches[0].findtext('accidental')=='sharp'}]
r={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['all_passed']
