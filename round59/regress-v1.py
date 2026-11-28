import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round59'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_dotted_note_reflow import plan
from source_document_ties import sha
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args()
OUT=ROOT/f'round59/prior-regression-{a.shard}-v1';OUT.mkdir(exist_ok=False);rows=[]
paths=sorted((ROOT/'round58'/f'prior-regression-{a.shard}-v1').glob('*.json'))
paths=[p for p in paths if p.name!='results.json']
for path in paths:
    old=json.loads(path.read_text());args={k:Path(v)for k,v in old['inference_inputs'].items()};args['beam_graph']=args.pop('beams');candidate=Path(old['candidate']);before=sha(candidate);t=time.time();p=plan(**args,candidate=candidate)
    (OUT/path.name).write_text(json.dumps(p,indent=2));row={'case':path.stem,'proposals':[(q['measure'],q['voice'])for q in p['proposals']],'reviews':len(p['review']),'seconds':round(time.time()-t,2),'original_candidate_unchanged':before==sha(candidate),'original_candidate_sha256':before};rows.append(row)
    (OUT/'progress.json').write_text(json.dumps({'completed':len(rows),'total':len(paths),'rows':rows},indent=2));print(json.dumps(row),flush=True)
    assert row['original_candidate_unchanged']
(OUT/'results.json').write_text(json.dumps({'completed':len(rows),'total':len(paths),'rows':rows},indent=2))
