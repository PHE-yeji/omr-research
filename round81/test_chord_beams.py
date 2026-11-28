"""A restored simultaneous chord joins only actual continuous beam rails."""
import argparse
import importlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round81'))
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
audit=json.loads((ROOT/'round81/music-recovery-v1/chishui/page-04/audit.json').read_text());case=ROOT/'round73/copisteria-first-v1/chishui/page-04'
result=importlib.import_module(a.module).plan(case,audit)if a.module else[]
checks=[{'name':'restored-chord-root-ends-both-source-beams','passed':len(result)==1 and result[0]['new_beams']=={'1':'end','2':'end'}},
    {'name':'source-connected-previous-chord-starts-both-beams','passed':len(result)==1 and any(n['new_beams']=={'1':'begin','2':'begin'}for n in result[0]['neighbor_changes'])}]
r={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['all_passed']
