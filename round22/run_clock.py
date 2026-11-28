import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round22'))
from mixed_attack_clock import plan,apply
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round22/clock-v1';OUT.mkdir(exist_ok=True);s=json.loads((ROOT/'round22/lobe-geometry/segmentation.json').read_text());b=json.loads((ROOT/'round22/lobe-geometry/beams.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans']
p=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp,ROOT/'accidental-cnn/experiment3/model.pt');(OUT/'plan.json').write_text(json.dumps(p,indent=2));print('proposals',[(v['measure'],v['baseline_roles'],v['output_roles'])for v in p['proposals']]);print('review',p['review'])
if p['proposals']:
    a=apply(p,ROOT/'round21/runner-page04-final/page-04/source.candidate.musicxml',OUT/'candidate.musicxml');(OUT/'audit.json').write_text(json.dumps(a,indent=2));print(a)
