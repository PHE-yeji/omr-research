import argparse
import json
import sys
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67';sys.path.insert(0,str(O))
from source_verified_tie_order import plan,apply
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--name',required=True);a=ap.parse_args();out=O/a.name;out.mkdir(exist_ok=False);p=plan(a.candidate);(out/'plan.json').write_text(json.dumps(p,indent=2));audit=apply(p,a.candidate,out/'candidate.musicxml');(out/'audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
