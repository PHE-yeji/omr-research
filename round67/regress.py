import argparse
import json
import sys
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67';sys.path.insert(0,str(O))
from source_verified_tie_order import plan,apply,sha
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();out=O/f'prior-regression-{a.shard}-v1';out.mkdir(exist_ok=False);paths=[p for p in sorted((R/'round61'/f'prior-regression-{a.shard}-v1').glob('*.json'))if p.name not in ['progress.json','results.json']];rows=[]
for source in paths:
 old=json.loads(source.read_text());candidate=Path(old['candidate']);before=sha(candidate);p=plan(candidate);target=out/(source.stem+'.musicxml');audit=apply(json.loads(json.dumps(p)),candidate,target);(out/(source.stem+'.json')).write_text(json.dumps({'plan':p,'audit':audit},indent=2));rows.append({'case':source.stem,'proposals':p['proposals'],'changes':audit['changes'],'source_unchanged':sha(candidate)==before,'candidate_exact_when_no_proposal':bool(p['proposals'])or target.read_bytes()==candidate.read_bytes()});assert rows[-1]['source_unchanged']and rows[-1]['candidate_exact_when_no_proposal'];(out/'progress.json').write_text(json.dumps({'completed':len(rows),'total':len(paths),'rows':rows},indent=2))
(out/'results.json').write_text(json.dumps({'completed':len(rows),'total':len(paths),'rows':rows},indent=2));print('completed',len(rows),'changed',sum(bool(q['changes'])for q in rows))
