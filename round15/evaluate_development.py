"""Evaluation-only complete cadenza using corrected sounding-register source."""
import argparse,collections,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
reference=json.loads((ROOT/'reference/op45-cadenza256-source-checked-v2.json').read_text());_,events=analyze(args.candidate)
fields=['measure_index','staff','onset','duration','pitch','type','actual_notes','normal_notes'];pitch=lambda e:e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
actual=[{**e,'pitch':pitch(e)}for e in events if e['measure_index']in[7,8,9]and not e['rest']]
count=lambda ee:collections.Counter(tuple(e[k]for k in fields)for e in ee);expected=count(reference['events']);observed=count(actual)
missing=[dict(zip(fields,e))for e in(expected-observed).elements()];extra=[dict(zip(fields,e))for e in(observed-expected).elements()]
root=ET.parse(args.candidate).getroot();free=[root.findall('part/measure')[mi-1].find('attributes/time/senza-misura')is not None for mi in[7,8,9]]
result={'candidate':str(args.candidate),'candidate_sha256':hashlib.sha256(args.candidate.read_bytes()).hexdigest(),
    'source_pitched_events':256,'observed_pitched_events':len(actual),'exact_pitch_staff_order_written_duration_matches':sum((expected&observed).values()),
    'complete_cadenza_pitch_rhythm_and_free_notation_pass':not missing and not extra and all(free),'all_three_systems_free_context':free,
    'missing':missing,'extra':extra,'development_sample':True,'reference_used_by_inference':False,'performance_seconds':None,
    'evaluation_reference_correction':'LilyPond relative note pitches already sounding; ottava affects engraving and is not an extra sounding octave',
    'general_goal_complete':False}
args.out.write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in['missing','extra']},indent=2))
