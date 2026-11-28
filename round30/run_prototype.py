import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round30'))
from numbered_clock import plan,apply
RUN=ROOT/'round29/unseen-op55no2/first-inference';CASE=RUN/'baseline/page-05';FINAL=RUN/'page-05';load=lambda p:json.loads(p.read_text(encoding='utf-8'))
p=plan(CASE/'source.png',CASE/'source.musicxml',CASE/'tokens.json',load(FINAL/'augmented-segmentation.json'),load(FINAL/'beam-graph.json'),load(FINAL/'source-events.json')['octave_spans'])
(ROOT/'round30/numbered-plan.json').write_text(json.dumps(p,indent=2))
a=apply(p,FINAL/'source.candidate.musicxml',ROOT/'round30/op55-development.musicxml');(ROOT/'round30/numbered-audit.json').write_text(json.dumps(a,indent=2));print(json.dumps({'proposals':len(p['proposals']),'review':p['review'],'audit':a}))
