"""MusicXML beam groups belong to the first note of the written chord."""
import argparse
import importlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round81'))
ap=argparse.ArgumentParser();ap.add_argument('--module',required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/chishui/page-04';audit=json.loads((ROOT/'round81/music-recovery-v1/chishui/page-04/audit.json').read_text());result=importlib.import_module(a.module).plan(case,audit)
nodes=list(ET.parse(audit['candidate']).getroot().iter('note'))
changes=[c for p in result for c in p['neighbor_changes']]
checks=[{'name':'neighbor-beam-owner-is-chord-first-node','passed':bool(changes)and all(nodes[c['new_ordinal']].find('chord')is None for c in changes)}]
r={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['all_passed']
