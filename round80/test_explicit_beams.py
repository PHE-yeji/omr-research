"""The printed sharp note completes the actual four-note double-beam group."""
import argparse
import importlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round80'))
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/yingshanhong/page-04';audit=json.loads((ROOT/'round80/music-recovery-v1/yingshanhong/page-04/audit.json').read_text())
proposals=importlib.import_module(a.module).plan(case,audit)if a.module else[]
checks=[{'name':'new-source-e-sharp3-has-both-end-beams','passed':len(proposals)==1 and proposals[0]['new_beams']=={'1':'end','2':'end'}}]
r={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['all_passed']
