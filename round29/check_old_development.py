import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round29'))
from closed_octave_transfer import plan,apply
C=ROOT/'round20/first-inference/baseline/page-04';OUT=ROOT/'round29/old-op15-control';OUT.mkdir(exist_ok=True);s=json.loads((C/'segmentation.json').read_text());p=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s);(OUT/'plan.json').write_text(json.dumps(p,indent=2));old=ROOT/'round28/entrypoints/new-page-on/page-04/source.candidate.musicxml';a=apply(p,old,OUT/'candidate.musicxml');(OUT/'audit.json').write_text(json.dumps(a,indent=2));print(json.dumps({'transactions':len(p['transactions']),'disproved_fragments':len(p['disproved_beam_fragments']),'changes':len(a['changes']),'same_bytes':old.read_bytes()==(OUT/'candidate.musicxml').read_bytes(),'refusals':a['not_applied']},indent=2))
