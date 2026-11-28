"""Full first-page source evaluation after a scheduler repair."""
import argparse,collections,hashlib,json,sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
reference=json.loads((ROOT/'reference/moonlight-page01-manual-author-source.json').read_text());stats,ee=analyze(args.candidate);fields=list(reference['events'][0])
def normalize(e):
    p='rest'if e['rest']else e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
    return {**{k:e[k]for k in fields if k!='pitch'},'pitch':p}
counter=lambda events:collections.Counter(tuple(e[k]for k in fields)for e in events)
a=counter(reference['events']);b=counter(list(map(normalize,ee)))
assert a==b,{'missing':list((a-b).elements()),'extra':list((b-a).elements())}
last=[e for e in ee if e['measure_index']==12];accompaniment=[e for e in last if e['voice']=='2']
assert [Fraction(e['onset'])for e in accompaniment]==[Fraction(i,3)for i in range(12)]
assert [e['staff']for e in accompaniment]==['1']*9+['2']*3
bass=[e for e in last if e['voice']=='5'];assert max(Fraction(e['onset'])+Fraction(e['duration'])for e in bass)==4
assert max(Fraction(e['onset'])+Fraction(e['duration'])for e in last)==4
schema().assertValid(__import__('lxml').etree.parse(str(args.candidate)));assert not stats['malformed']
result={'work':'Moonlight first movement PDF page1','scope':reference['scope'],'source_pitches_exact':200,'all_visible_rhythm_events_exact':205,
 'complete_last_accompaniment12_has_one_cross_staff_voice':True,'sustained_bass_keeps_separate_voice':True,'last_measure_endpoint_quarters':'4',
 'source_last_four_corrected_onsets':['3','3','10/3','11/3'],'development_sample':True,'independent_new_work':False,
 'remaining22_pages_tested':False,'dynamics_slurs_ties_beam_engraving_certified':False,'xsd_valid':True,
 'candidate_sha256':hashlib.sha256(args.candidate.read_bytes()).hexdigest(),'reference_used_by_inference':False,'general_goal_complete':False}
args.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
