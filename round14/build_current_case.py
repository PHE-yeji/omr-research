"""Fresh actual geometry + all current postpasses from one existing baseline."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_cadenza import build,export_candidate
from beam_endpoints import recover_long_stems
from beam_graph import detect
from beam_groups import consolidate
from source_accidentals import plan as accidentals,apply as apply_accidentals
from source_clock import plan as clock,apply as apply_clock
from short_octave_source import plan as short,apply as apply_short
from partial_source_rhythm import plan as local,apply as apply_local
from voice_serialization import canonicalize
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--case',type=Path,required=True);ap.add_argument('--segmentation',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
args.out.mkdir(exist_ok=True,parents=True);c=args.case;s=json.loads(args.segmentation.read_text());raw=detect(c/'source.png',s)
(args.out/'raw-beam-graph.json').write_text(json.dumps(raw,indent=2));raw=recover_long_stems(c/'source.png',raw,s);bb=consolidate(c/'source.png',raw)
(args.out/'beam-graph.json').write_text(json.dumps(bb,indent=2));g=build(c/'source.png',c/'source.musicxml',c/'tokens.json',s,bb,ROOT/'accidental-cnn/experiment3/model.pt',True)
(args.out/'source-events.json').write_text(json.dumps(g,indent=2));candidate=args.out/'candidate.musicxml';export_candidate(g,candidate)
p=accidentals(c/'source.png',c/'source.musicxml',c/'tokens.json',s,ROOT/'accidental-cnn/experiment3/model.pt',g['targets']);apply_accidentals(p,candidate,candidate)
p=clock(c/'source.png',c/'source.musicxml',c/'tokens.json',s,bb,g['targets']);a=apply_clock(p,candidate,candidate);ex=set(g['targets'])|{x['measure']for x in a['changed_measures']}
p=short(c/'source.png',c/'source.musicxml',c/'tokens.json',s,g['targets']);a=apply_short(p,candidate,candidate);ex|={x['measure']for x in a['changes']}
p=local(c/'source.png',c/'source.musicxml',c/'tokens.json',s,bb,ex);apply_local(p,candidate,candidate);canonicalize(candidate,candidate);schema().assertValid(etree.parse(str(candidate)))
print(json.dumps({'case':str(c),'targets':g['targets'],'candidate':str(candidate),'xsd_valid':True}),flush=True)
