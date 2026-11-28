import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round27'))
from anchor_source_clock import plan,apply
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round27/clock-v1';OUT.mkdir(exist_ok=True)
s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];p=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp,ROOT/'accidental-cnn/experiment3/model.pt');(OUT/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,ROOT/'round26/entrypoints/new-page-on/page-04/source.candidate.musicxml',OUT/'candidate.musicxml');(OUT/'audit.json').write_text(json.dumps(a,indent=2));print(json.dumps({'proposals':[r['measure']for r in p['proposals']],'review':p['review'],'audit':a},indent=2))
