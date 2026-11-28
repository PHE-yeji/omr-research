import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from source_accidentals import plan,apply
ap=argparse.ArgumentParser();ap.add_argument('--case',type=Path,required=True);ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--seg',type=Path);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
seg=json.loads((args.seg or args.case/'segmentation.json').read_text())
p=plan(args.case/'source.png',args.case/'source.musicxml',args.case/'tokens.json',seg,ROOT/'accidental-cnn/experiment3/model.pt')
(args.out/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,args.candidate,args.out/'candidate.musicxml')
print(json.dumps({'changes':[{k:c[k]for k in ['note_ordinal','measure','staff','onset','step','octave','original_alter','new_alter','reason']}for c in p['changes']],'source_glyphs':len(p['source_glyph_evidence']),'review':len(p['review']),'sha256':a['candidate_sha256']},indent=2))
