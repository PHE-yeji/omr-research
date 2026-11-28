import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from source_clock import plan,apply
ap=argparse.ArgumentParser();ap.add_argument('--case',type=Path,required=True);ap.add_argument('--cache',type=Path,required=True);ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
s=json.loads((args.cache/'augmented-segmentation.json').read_text());b=json.loads((args.cache/'beam-graph.json').read_text())
p=plan(args.case/'source.png',args.case/'source.musicxml',args.case/'tokens.json',s,b)
(args.out/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,args.candidate,args.out/'candidate.musicxml')
print(json.dumps({'proposal_count':len(p['proposals']),'changes':a['timing_or_voice_changes'],'reviews':p['review'],'sha256':a['candidate_sha256']},indent=2))
