import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round23'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from mixed_attack_clock import plan,apply
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round22/runner-page04/page-04';OUT=ROOT/'round23/clock-v1';OUT.mkdir(exist_ok=True);g=json.loads((CACHE/'source-attack-clock-plan.json').read_text());s=g['local_chord_segmentation'];b=g['local_beams'];sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];p=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp,ROOT/'accidental-cnn/experiment3/model.pt');(OUT/'plan.json').write_text(json.dumps(p,indent=2));print('proposals',[(v['measure'],v['baseline_roles'],v['output_roles'])for v in p['proposals']]);print('review',p['review'])
if p['proposals']:
    a=apply(p,ROOT/'round22/runner-page04/page-04/source.candidate.musicxml',OUT/'candidate.musicxml');(OUT/'audit.json').write_text(json.dumps(a,indent=2));print(a)
