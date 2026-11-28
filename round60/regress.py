import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_ordinary_staff_clock import plan
from source_document_ties import sha
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();OUT=ROOT/f'round60/prior-regression-{a.shard}-v1';OUT.mkdir(exist_ok=False);records=[]
paths=sorted((ROOT/'round59'/f'prior-regression-{a.shard}-v2').glob('*.json'));paths=[p for p in paths if p.name not in['progress.json','results.json']]
for path in paths:
    old=json.loads(path.read_text());args={k:Path(v)for k,v in old['inference_inputs'].items()};candidate=Path(old['candidate']);before=sha(candidate);t=time.time();q=plan(**args,candidate=candidate);(OUT/path.name).write_text(json.dumps(q,indent=2));records.append({'case':path.stem,'proposals':[(p['measure'],p['staff'])for p in q['proposals']],'reviews':len(q['review']),'seconds':time.time()-t,'original_candidate_unchanged':sha(candidate)==before});(OUT/'progress.json').write_text(json.dumps({'completed':len(records),'total':len(paths),'rows':records},indent=2));print(json.dumps(records[-1]),flush=True);assert records[-1]['original_candidate_unchanged']
(OUT/'results.json').write_text(json.dumps({'completed':len(records),'total':len(paths),'rows':records},indent=2))
