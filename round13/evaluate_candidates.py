"""Evaluation only: compares exact complete-page source notation fields."""
import argparse,collections,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('candidate',type=Path);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
reference=json.loads((ROOT/'reference/pathetique-adagio-page01-manual-author-source.json').read_text());expected=reference['events']
stats,events=analyze(args.candidate)
fields=list(expected[0])
def row(e):
    p='rest' if e['rest'] else e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
    return {**{k:e[k]for k in fields if k!='pitch'},'pitch':p}
observed=list(map(row,events))
def count(rows,keys):return collections.Counter(tuple(e[k]for k in keys)for e in rows)
joint=count(expected,fields)&count(observed,fields)
pitchkeys=['measure_index','staff','pitch','rest'];pitch=count(expected,pitchkeys)&count(observed,pitchkeys)
missing=[dict(zip(fields,e))for e in(count(expected,fields)-count(observed,fields)).elements()]
extra=[dict(zip(fields,e))for e in(count(observed,fields)-count(expected,fields)).elements()]
result={'candidate':str(args.candidate),'candidate_sha256':hashlib.sha256(args.candidate.read_bytes()).hexdigest(),
 'pitched_events':stats['pitched_notes'],'source_pitched_voice_events':267,'source_notes_and_rests':272,
 'pitch_staff_measure_matches':sum(v for k,v in pitch.items()if not k[-1]),
 'joint_pitch_staff_rhythm_matches':sum(v for k,v in joint.items()if not k[fields.index('rest')]),
 'joint_notes_and_rests_matches':sum(joint.values()),'whole_page_pass':not missing and not extra,
 'missing':missing,'extra':extra,'reference_used_by_inference':False,'development_sample':True,
 'expressive_marks_certified':False}
args.out.write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['missing','extra']},indent=2))
