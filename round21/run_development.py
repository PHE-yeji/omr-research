import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round21'))
from measured_backbone import plan,apply
c=ROOT/'round20/first-inference/baseline/page-04';cache=ROOT/'round20/first-inference/page-04';out=ROOT/'round21/development-v1';out.mkdir(exist_ok=True)
seg=json.loads((cache/'augmented-segmentation.json').read_text());beams=json.loads((cache/'beam-graph.json').read_text());graph=json.loads((cache/'source-events.json').read_text())
p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',seg,beams,graph['octave_spans'],ROOT/'accidental-cnn/experiment3/model.pt')
(out/'plan.json').write_text(json.dumps(p,indent=2));print('proposals',[(v['part'],v['measure'],v['baseline_roles'],v['output_roles'])for v in p['proposals']]);print('review',p['review'])
if p['proposals']:
    a=apply(p,ROOT/'round20/development-pitch-v1/candidate.musicxml',out/'candidate.musicxml')
    (out/'audit.json').write_text(json.dumps(a,indent=2));print(a)
