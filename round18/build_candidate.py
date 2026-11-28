import json,runpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round18'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from partial_group_plan import plan
from partial_export import apply
d=runpy.run_path(str(ROOT/'round18/probe_partial.py'));stats,events=d['analyze'](d['case']/'source.musicxml')
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
r=plan(d['case']/'source.png',d['b'],d['notes'],d['owned'],stats,events,d['g']['attacks'],d['s']);out=args.out;out.mkdir(exist_ok=True)
(out/'plan.json').write_text(json.dumps(r,indent=2));audit=apply(d['g'],r['proposals'],d['folder']/'source-document-meter/page-04.musicxml',out/'candidate.musicxml');(out/'audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
