"""Recovered words attach to the three actual simultaneous-attack roots."""
import argparse
import importlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round82'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
base=ROOT/'round82/music-candidates-v1/jiewo/page-05/candidate.musicxml';file=base
if a.module:file=Path(importlib.import_module(a.module).export('jiewo',5,a.out/'export')['candidate'])
nodes=list(ET.parse(file).getroot().iter('note'));events=analyze(file)[1];observed=[]
for n,e in zip(nodes,events):
    if e['part']==2 and e['measure_index']==6:
        observed.extend((e['onset'],e['chord'],l.findtext('text'))for l in n.findall('lyric'))
checks=[{'name':'source-bu-yan-er-attach-on-one-two-three-not-to-chord-members','passed':observed==[('1',False,'不'),('2',False,'言'),('3',False,'而')]},
    {'name':'lyrics-do-not-change-musical-events','passed':analyze(base)==analyze(file)}]
r={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['all_passed']
