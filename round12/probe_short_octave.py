import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from short_octave_source import plan,apply
c=ROOT/'round11/op53-full-entrypoint/baseline/page-05';cache=ROOT/'round11/op53-full-entrypoint/page-05';out=ROOT/'round12/short-op53-first';out.mkdir(exist_ok=True)
s=json.loads((cache/'augmented-segmentation.json').read_text());p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',s)
(out/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,cache/'source.candidate.musicxml',out/'candidate.musicxml')
print(json.dumps({'spans':len(p['spans']),'changes':p['changes'],'reviews':p['review'],'sha256':a['candidate_sha256']},indent=2))
