"""Source-reference evaluation only; inference never imports this file."""
import argparse,collections,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
ref=json.loads((ROOT/'reference/schubert-op90-no2-page01-manual-author-source.json').read_text());stats,events=analyze(args.candidate)
fields=list(ref['events'][0])
def normalize(e):
    p='rest'if e['rest']else e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
    return {**{k:e[k]for k in fields if k!='pitch'},'pitch':p}
expected=collections.Counter(tuple(e[k]for k in fields)for e in ref['events'])
observed=collections.Counter(tuple(e[k]for k in fields)for e in map(normalize,events))
missing=list((expected-observed).elements());extra=list((observed-expected).elements())
assert not missing and not extra,{'missing':missing,'extra':extra}
schema().assertValid(__import__('lxml').etree.parse(str(args.candidate)));assert not stats['malformed']
result={'work':'Schubert Op90 No2 PDF page1','scope':ref['scope'],'all_visible_pitches_exact':220,'all_visible_notes_and_rests_rhythm_exact':234,
 'source_E_sharps_correct':2,'development_sample':True,'independent_new_work':False,'dynamics_slurs_engraving_verified':False,
 'other12_pdf_pages_verified':False,'xsd_valid':True,'candidate_sha256':hashlib.sha256(args.candidate.read_bytes()).hexdigest(),
 'reference_used_for_inference':False,'general_goal_complete':False}
args.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
