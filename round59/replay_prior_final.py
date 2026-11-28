"""Replay final owning imports against retained 33-page pre-route plans."""
import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
import run_source_supported
from source_dotted_note_reflow import plan
from source_document_ties import sha
OUT=ROOT/'round59/prior-owning-route-replay';OUT.mkdir(exist_ok=False);rows=[]
for shard in [0,1]:
    old_dir=ROOT/f'round59/prior-regression-{shard}-v2'
    for path in sorted(old_dir.glob('*.json')):
        if path.name in ['progress.json','results.json']:continue
        old=json.loads(path.read_text());args={k:Path(v)for k,v in old['inference_inputs'].items()};candidate=Path(old['candidate']);before=sha(candidate);p=plan(**args,candidate=candidate);assert p==old and sha(candidate)==before
        (OUT/path.name).write_text(json.dumps(p,indent=2));rows.append({'case':path.stem,'plan_deep_equal':True,'candidate_unchanged':True,'new_proposals':len(p['proposals'])});(OUT/'progress.json').write_text(json.dumps({'completed':len(rows),'total':33,'rows':rows},indent=2));print(path.stem,flush=True)
assert len(rows)==33
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':33,'rows':rows},indent=2))
