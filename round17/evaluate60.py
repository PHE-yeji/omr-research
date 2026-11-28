"""Evaluation-only source sequence for Op27 printed bar52, entire60 notes."""
import argparse,collections,hashlib,json,re,sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
rh="bes aes ces g aes g ces ges aeses ges ces f, ges f ces' e, f e ces' ees, fes ees ces' eeses, des ees des c des ees f ges aes bes ces des f ees des ces aes f des ces aes f des ces"
lh="des f' aes, f' ces f, des f' aes, f' ces f,"
def relative(text,first_octave):
    previous=None;out=[]
    for token in text.split():
        match=re.fullmatch(r'([a-g])(eses|es|isis|is)?([,\x27]*)',token);assert match,token
        step,acc,marks=match.groups();index='cdefgab'.index(step)
        if previous is None:current=first_octave*7+index
        else:
            candidates=[k*7+index for k in range(previous//7-2,previous//7+3)];current=min(candidates,key=lambda k:abs(k-previous));current+=7*(marks.count("'")-marks.count(','))
        out.append(step.upper()+{None:'','es':'b','eses':'bb','is':'#','isis':'##'}[acc]+str(current//7));previous=current
    return out
right=relative(rh,6);left=relative(lh,3);assert len(right)==48 and len(left)==12
events=[]
for staff,pitches,duration,actual,normal in [('1',right,Fraction(1,16),'48','12'),('2',left,Fraction(1,4),None,None)]:
    for i,p in enumerate(pitches):events.append({'staff':staff,'onset':str(i*duration),'duration':str(duration),'pitch':p,'type':'16th','actual_notes':actual,'normal_notes':normal})
reference={'scope':'PDFpage5 localmeasure3, printedbar52: entire RH48 plus LH12; written16ths48:12 versus normal16ths',
 'basis':'Original PDF source staff: first written RH Bb5 under8va soundsBb6, LH Db3. Author LilyPond evaluation-only lines398-409 and815-816 confirm relative spelling and12/48. Ottava is not added twice.',
 'author':'Scott Horne and Keith OHara, Mutopia486, Debussy1915 edition','license':'CC BY-SA3.0','source_relative_rh':rh,'source_relative_lh':lh,'events':events,'reference_used_by_inference':False}
(ROOT/'reference/op27-bar52-60-source-checked.json').write_text(json.dumps(reference,indent=2))
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
_,ee=analyze(a.candidate);pitch=lambda e:e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
observed=[{**e,'pitch':pitch(e)}for e in ee if e['measure_index']==3 and not e['rest']];fields=list(events[0]);count=lambda ee:collections.Counter(tuple(e[k]for k in fields)for e in ee)
expected=count(events);actual=count(observed);missing=[dict(zip(fields,e))for e in(expected-actual).elements()];extra=[dict(zip(fields,e))for e in(actual-expected).elements()]
result={'candidate':str(a.candidate),'sha256':hashlib.sha256(a.candidate.read_bytes()).hexdigest(),'source_notes':60,'observed_notes':len(observed),'exact_pitch_staff_order_duration_ratio_matches':sum((expected&actual).values()),'complete_measure_pass':expected==actual,'missing':missing,'extra':extra,'development_sample':True,'whole_page_accuracy_claimed':False,'general_goal_complete':False}
a.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
