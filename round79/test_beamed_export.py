"""Exporter preserves existing polyphony and lyrics while filling real gaps."""
import argparse
import importlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round79'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
base=ROOT/'round78/final-candidates-v4/chishui/page-06/candidate.musicxml';file=base
if a.module:
    audit=importlib.import_module(a.module).export(ROOT/'round73/copisteria-first-v1/chishui/page-06',base,a.out/'export')
    file=Path(audit['candidate'])
events=analyze(file)[1]
expected=[(2,'3/4','A'),(8,'3/4','C')]
checks=[{'name':'both-real-source-sixteenth-gaps-filled','passed':all(any(e['part']==1 and e['measure_index']==mi and e['onset']==on and e['step']==step and e['octave']=='4'if step=='A'else e['part']==1 and e['measure_index']==mi and e['onset']==on and e['step']==step and e['octave']=='5'for e in events)for mi,on,step in expected)}]
oldlyrics=[ET.tostring(n)for n in ET.parse(base).getroot().iter('lyric')];newlyrics=[ET.tostring(n)for n in ET.parse(file).getroot().iter('lyric')]
checks.append({'name':'all-existing-lyrics-exact','passed':oldlyrics==newlyrics})
result={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
