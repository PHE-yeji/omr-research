import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round19'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from ornament_export import apply
g=json.loads((ROOT/'round19/geometry-v1/source-events.json').read_text());p=json.loads((ROOT/'round19/ornament-plan-v1.json').read_text());out=ROOT/'round19/editorial-v1';out.mkdir(exist_ok=True)
a=apply(g,p['proposals'],ROOT/'round19/geometry-v1/candidate.musicxml',out/'candidate.musicxml');(out/'audit.json').write_text(json.dumps(a,indent=2));print(json.dumps(a,indent=2))
