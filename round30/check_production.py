import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_numbered_clock import plan,apply
load=lambda p:json.loads(p.read_text());RUN=ROOT/'round29/unseen-op55no2/first-inference';CASE=RUN/'baseline/page-05';FINAL=RUN/'page-05'
p=plan(CASE/'source.png',CASE/'source.musicxml',CASE/'tokens.json',load(FINAL/'augmented-segmentation.json'),load(FINAL/'beam-graph.json'),load(FINAL/'source-events.json')['octave_spans']);(ROOT/'round30/production-plan.json').write_text(json.dumps(p,indent=2));a=apply(p,FINAL/'source.candidate.musicxml',ROOT/'round30/op55-development.musicxml');assert [r['measure']for r in a['changes']]==[1],a
second=ROOT/'round30/idempotent.musicxml';b=apply(p,ROOT/'round30/op55-development.musicxml',second);assert not b['changes']and second.read_bytes()==(ROOT/'round30/op55-development.musicxml').read_bytes();(ROOT/'round30/production-audit.json').write_text(json.dumps({'first':a,'second':b,'idempotent_byte_identity':True},indent=2));print(json.dumps(a))
