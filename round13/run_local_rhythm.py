"""Cached real-image source pass; never reads evaluation reference."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from partial_source_rhythm import plan,apply
from voice_serialization import canonicalize
ap=argparse.ArgumentParser();ap.add_argument('--case',type=Path,required=True);ap.add_argument('--cache',type=Path,required=True)
ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--image',type=Path);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
p=plan(args.image or args.case/'source.png',args.case/'source.musicxml',args.case/'tokens.json',
    json.loads((args.cache/'augmented-segmentation.json').read_text()),json.loads((args.cache/'beam-graph.json').read_text()))
(args.out/'plan.json').write_text(json.dumps(p,indent=2))
result=apply(p,args.candidate,args.out/'candidate.musicxml');canonicalize(args.out/'candidate.musicxml',args.out/'candidate.musicxml')
print(json.dumps({'proposals':[{k:c[k]for k in ['part','measure','kind','edits']}for c in p['proposals']],
 'review':p['review'],'source_groups_validated':p['source_groups_validated']},indent=2))
