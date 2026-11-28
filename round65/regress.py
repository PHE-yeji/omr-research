import argparse,json,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round65'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_symbol_owned_chord_clock_v3 import plan
from source_document_ties import sha
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();O=R/f'round65/prior-regression-{a.shard}-v1';O.mkdir(exist_ok=False);rows=[];paths=sorted((R/'round61'/f'prior-regression-{a.shard}-v1').glob('*.json'));paths=[p for p in paths if p.name not in ['progress.json','results.json']]
for path in paths:
 old=json.loads(path.read_text());args={k:Path(v)for k,v in old['inference_inputs'].items()};candidate=Path(old['candidate']);before=sha(candidate);t=time.time();p=plan(**args,candidate=candidate);(O/path.name).write_text(json.dumps(p,indent=2));rows.append({'case':path.stem,'proposals':[q['measure']for q in p['proposals']],'reviews':len(p['review']),'seconds':time.time()-t,'original_candidate_unchanged':before==sha(candidate)});(O/'progress.json').write_text(json.dumps({'completed':len(rows),'total':len(paths),'rows':rows},indent=2));print(rows[-1],flush=True);assert rows[-1]['original_candidate_unchanged']
(O/'results.json').write_text(json.dumps({'completed':len(rows),'total':len(paths),'rows':rows},indent=2))
