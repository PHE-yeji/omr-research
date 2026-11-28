"""Evaluation only: printedbar45 all visible pitched roles, including grace."""
import argparse,collections,hashlib,json,sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
rh='F#6 Gb6 F6 E6 Gb5 Eb6 D6 Db6 Eb5 C6 Bb5 A5 C5 Ab5 G5 Gb5'.split()
lh='F#3 A3 Eb3 C4 Gb3 Ab3 Ab2 Gb4 Ab3 Gb4 C4 Eb3'.split()
expected=[]
def event(staff,pitch,onset,duration,type_,actual=None,normal=None,grace=False):
    return {'staff':staff,'pitch':pitch,'onset':str(onset),'duration':str(duration),'type':type_,'actual_notes':actual,'normal_notes':normal,'grace':grace}
expected.append(event('1','F#5',0,0,'eighth',grace=True))
for i,p in enumerate(rh):expected.append(event('1',p,0 if i==0 else Fraction(1,2)+Fraction(i-1,6),Fraction(1,2)if i==0 else Fraction(1,6),'eighth'if i==0 else'16th',None if i==0 else'3',None if i==0 else'2'))
for i,p in enumerate(lh):expected.append(event('2',p,Fraction(i,4),Fraction(1,4),'16th'))
expected.append(event('2','Eb3',Fraction(1,2),1,'quarter'))
reference={'scope':'Op27 PDFpage4 localmeasure8 printed45:28 normal heads, one additional sustainedquarter role on sharedEb3, one graceF#5;30 pitched roles',
 'basis':'Actual full source crop round18/op27-p4-m8-source.png and author LilyPond evaluation-only lines344-357,767-800. RH five printed3 groups after ordinary eighth; LH twelve ordinary16ths plus independent upstem quarter. No hidden author-only notes counted.',
 'source_author':'Scott Horne and Keith OHara, Mutopia486, Debussy1915 edition','license':'CC BY-SA3.0','events':expected,'reference_used_by_inference':False}
(ROOT/'reference/op27-bar45-30-source-checked.json').write_text(json.dumps(reference,indent=2))
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
_,ee=analyze(a.candidate);pitch=lambda e:e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
observed=[{**e,'pitch':pitch(e)}for e in ee if e['measure_index']==8 and not e['rest']];fields=list(expected[0]);count=lambda rr:collections.Counter(tuple(e[k]for k in fields)for e in rr)
ex,ob=count(expected),count(observed);missing=[dict(zip(fields,e))for e in(ex-ob).elements()];extra=[dict(zip(fields,e))for e in(ob-ex).elements()]
result={'candidate':str(a.candidate),'candidate_sha256':hashlib.sha256(a.candidate.read_bytes()).hexdigest(),'source_pitched_roles':30,'observed_pitched_roles':len(observed),'exact_pitch_staff_onset_duration_ratio_grace_matches':sum((ex&ob).values()),'complete_measure_pass':ex==ob,'missing':missing,'extra':extra,'development_sample':True,'whole_page_certified':False,'general_goal_complete':False}
a.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
