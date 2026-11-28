import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round29'))
from closed_octave_transfer import plan,apply
C=ROOT/'round28/unseen-op62/first-inference/baseline/page-06';OUT=ROOT/'round29/op62-v1';OUT.mkdir(exist_ok=True);s=json.loads((C/'segmentation.json').read_text());p=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s);(OUT/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,ROOT/'round28/unseen-op62/first-inference/page-06/source.candidate.musicxml',OUT/'candidate.musicxml');(OUT/'audit.json').write_text(json.dumps(a,indent=2));print(json.dumps({'transactions':len(p['transactions']),'disproved_fragments':len(p['disproved_beam_fragments']),'still_unassigned':p['still_unassigned_source_heads'],'publication':p['publication_audit'],'applied':len(a['changes']),'not_applied':a['not_applied']},indent=2))
