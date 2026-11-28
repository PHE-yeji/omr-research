"""Transfer owning chord/timing changes while retaining earlier refined music/text."""
import argparse
import importlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round82'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
base=ROOT/'round81/final-candidates-v2/jiewo/page-05/candidate.musicxml';file=base
if a.module:file=Path(importlib.import_module(a.module).export('jiewo',5,a.out/'export')['candidate'])
events=[e for e in analyze(file)[1]if e['part']==2 and e['measure_index']==6]
expected=[('C','0',False),('C','1',False),('E','1',True),('C','2',False),('E','2',True),('C','3',False),('E','3',True)]
checks=[{'name':'refined-output-recovers-last-chord-and-corrects-earlier-time','passed':[(e['step'],e['onset'],e['chord'])for e in events]==expected}]
before=ET.parse(base).getroot();after=ET.parse(file).getroot()
checks.append({'name':'all-existing-Chinese-lyric-nodes-retained','passed':[ET.tostring(l)for l in before.iter('lyric')]==[ET.tostring(l)for l in after.iter('lyric')]})
checks.append({'name':'earlier-refined-piano-part-stays-exact','passed':ET.tostring(before.findall('part')[4])==ET.tostring(after.findall('part')[4])})
r={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['all_passed']
