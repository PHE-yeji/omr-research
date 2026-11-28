"""Frozen new-work full first-page evaluation; no inference imports."""
import collections,hashlib,json,sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
out=ROOT/'round11/new-work';expected=[]
def add(mi,staff,onset,duration,pitch,type,dots=0,ratio=None):
    expected.append({'measure_index':mi,'staff':str(staff),'onset':str(Fraction(onset)),'duration':str(Fraction(duration)),
      'pitch':pitch,'rest':pitch=='rest','type':type,'dots':dots,'actual_notes':str(ratio[0])if ratio else None,'normal_notes':str(ratio[1])if ratio else None})
secondary=[
 'G#3 C#4 E4 G#3 C#4 E4 G#3 C#4 E4 G#3 C#4 E4',
 'G#3 C#4 E4 G#3 C#4 E4 G#3 C#4 E4 G#3 C#4 E4',
 'A3 C#4 E4 A3 C#4 E4 A3 D4 F#4 A3 D4 F#4',
 'G#3 B#3 F#4 G#3 C#4 E4 G#3 C#4 D#4 F#3 B#3 D#4',
 'E3 G#3 C#4 G#3 C#4 E4 G#3 C#4 E4 G#3 C#4 E4',
 'G#3 D#4 F#4 G#3 D#4 F#4 G#3 D#4 F#4 G#3 D#4 F#4',
 'G#3 C#4 E4 G#3 C#4 E4 A3 C#4 F#4 A3 C#4 F#4',
 'G#3 B3 E4 G#3 B3 E4 A3 B3 D#4 A3 B3 D#4',
 'G#3 B3 E4 G#3 B3 E4 G#3 B3 E4 G#3 B3 E4',
 'G3 B3 E4 G3 B3 E4 G3 B3 E4 G3 B3 E4',
 'G3 B3 F4 G3 B3 F4 G3 B3 F4 G3 B3 F4',
 'G3 C4 E4 G3 B3 E4 G3 C#4 E4 F#3 C#4 E4']
for mi,line in enumerate(secondary,1):
    assert len(line.split())==12
    for i,p in enumerate(line.split()):
        staff=2 if mi==5 and i<3 or mi==12 and i>=9 else 1
        add(mi,staff,Fraction(i,3),Fraction(1,3),p,'eighth',ratio=(3,2))
main={5:[(2,1,'rest','quarter',0),(3,'3/4','G#4','eighth',1),('15/4','1/4','G#4','16th',0)],
 6:[(0,3,'G#4','half',1),(3,'3/4','G#4','eighth',1),('15/4','1/4','G#4','16th',0)],
 7:[(0,2,'G#4','half',0),(2,2,'A4','half',0)],
 8:[(0,2,'G#4','half',0),(2,1,'F#4','quarter',0),(3,1,'B4','quarter',0)],
 9:[(0,1,'E4','quarter',0),(1,1,'rest','quarter',0),(2,2,'rest','half',0)],
 10:[(0,2,'rest','half',0),(2,1,'rest','quarter',0),(3,'3/4','G4','eighth',1),('15/4','1/4','G4','16th',0)],
 11:[(0,3,'G4','half',1),(3,'3/4','G4','eighth',1),('15/4','1/4','G4','16th',0)],
 12:[(0,3,'G4','half',1),(3,1,'F#4','quarter',0)]}
for mi,aa in main.items():
    for onset,duration,p,type,dots in aa:add(mi,1,onset,duration,p,type,dots)
bottom={1:[(0,4,'C#3 C#2','whole')],2:[(0,4,'B2 B1','whole')],
 3:[(0,2,'A2 A1','half'),(2,2,'F#2 F#1','half')],4:[(0,2,'G#2 G#1','half'),(2,2,'G#2 G#1','half')],
 5:[(0,4,'C#3 G#2 C#2','whole')],6:[(0,4,'B#2 G#2 B#1','whole')],
 7:[(0,2,'C#3 C#2','half'),(2,2,'F#2 F#1','half')],8:[(0,2,'B2 B1','half'),(2,2,'B2 B1','half')],
 9:[(0,4,'E3 E2','whole')],10:[(0,4,'E3 E2','whole')],11:[(0,4,'D3 D2','whole')],
 12:[(0,1,'C3 C2','quarter'),(1,1,'B2 B1','quarter'),(2,2,'A#2 A#1','half')]}
for mi,aa in bottom.items():
    for onset,duration,pitches,type in aa:
        for p in pitches.split():add(mi,2,onset,duration,p,type)
assert len(expected)==205 and sum(not e['rest']for e in expected)==200
reference={'scope':'Full PDF page1 printed bars1-12, all200 visible pitched notes and5 rests, physical staff, written type/dots, exact onsets/durations and ratios; invisible skips excluded. Slurs, pedal/dynamics, beam engraving and tie shape not certified.',
 'method':'Explicit absolute source transcription from rendered first page; evaluation-only typesetter source topmain/topsecondary/bottom cross-check.',
 'pdf_sha256':json.loads((out/'source.json').read_text())['sha256'],'events':expected,'reference_used_by_inference':False}
(ROOT/'reference/moonlight-page01-manual-author-source.json').write_text(json.dumps(reference,indent=2))
path=ROOT/'round11/moonlight-independent-test/page-01/source.candidate.musicxml';stats,events=analyze(path)
def normalize(e):
    p='rest'if e['rest']else e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
    return {**{k:e[k]for k in expected[0]if k!='pitch'},'pitch':p}
observed=list(map(normalize,events));fields=list(expected[0]);count=lambda ee,ff:collections.Counter(tuple(e[k]for k in ff)for e in ee)
joint=count(expected,fields)&count(observed,fields)
pitch_fields=['measure_index','staff','pitch','rest'];pitch_matches=count(expected,pitch_fields)&count(observed,pitch_fields)
rhythm_fields=[k for k in fields if k!='pitch'];rhythm_matches=count(expected,rhythm_fields)&count(observed,rhythm_fields)
missing=[dict(zip(fields,e))for e in (count(expected,fields)-count(observed,fields)).elements()]
extra=[dict(zip(fields,e))for e in (count(observed,fields)-count(expected,fields)).elements()]
schema().assertValid(__import__('lxml').etree.parse(str(path)));assert not stats['malformed']
frozen=json.loads((out/'frozen-before-new-work.json').read_text());assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
manifest=json.loads((ROOT/'round11/moonlight-independent-test/manifest.json').read_text())
result={'work':'Beethoven Moonlight Sonata Op27 No2 first movement','scope':reference['scope'],
 'independent_new_work_at_run':True,'frozen_input_code_model_font_files_unchanged':len(frozen),
 'source_pitched_notes':200,'observed_pitched_notes':stats['pitched_notes'],'pitch_staff_measure_multiset_matches':sum(v for k,v in pitch_matches.items()if k[3]is False),
 'joint_pitch_staff_onset_duration_type_ratio_matches':sum(v for k,v in joint.items()if k[fields.index('rest')]is False),
 'visible_notes_and_rests_expected':205,'visible_rhythm_event_matches':sum(rhythm_matches.values()),
 'missing_or_mistimed_events':missing,'extra_or_mistimed_events':extra,'whole_page_pitch_and_rhythm_pass':not missing and not extra,
 'last_group_expected_onsets':['3','10/3','11/3'],'last_group_observed_onsets':['4','13/3','14/3'],
 'top_quarter_expected_onset':'3','top_quarter_observed_onset':'4','expected_measure_endpoint_quarters':'4','observed_endpoint_quarters':'5',
 'ordinary_accidental_pass_changes':manifest['pages'][0]['source_accidental_pitch_changes'],
 'candidate_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'reference_used_by_inference':False,
 'remaining22_pages_tested':False,'dynamics_slurs_beams_ties_certified':False,'general_goal_complete':False}
(out/'frozen-test-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
