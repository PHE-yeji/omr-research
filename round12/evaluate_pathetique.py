"""Evaluation-only complete16-bar first-page source transcription."""
import collections,hashlib,json,sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
out=ROOT/'round12/new-work';expected=[]
types={1:'whole',2:'half',4:'quarter',8:'eighth',16:'16th',32:'32nd'}
def stream(mi,staff,items):
    cursor=Fraction(0)
    for pitches,written,*ratio in items:
        number=int(written.rstrip('.'));dots=len(written)-len(written.rstrip('.'));base=Fraction(4,number)
        duration=sum([base/Fraction(2**i)for i in range(dots+1)])
        actual,normal=(ratio[0]if ratio else(None,None))
        if actual is not None:duration*=Fraction(normal,actual)
        if pitches!='skip':
            for pitch in pitches.split():expected.append({'measure_index':mi,'staff':str(staff),'onset':str(cursor),'duration':str(duration),
              'pitch':pitch,'rest':pitch=='rest','type':types[number],'dots':dots,'actual_notes':str(actual)if actual else None,'normal_notes':str(normal)if normal else None})
        cursor+=duration
    assert cursor==2,(mi,staff,cursor)
main={1:[('C4','4'),('Bb3','4')],2:[('Eb4','4.'),('Db4','8')],3:[('C4','8'),('Eb4','8'),('Ab4','8'),('Bb4','8')],
 4:[('Eb4','4.'),('E4','8')],5:[('F4','4'),('Bb3','8.'),('C4','32'),('Db4','32')],6:[('Eb4','4'),('A3','4')],
 7:[('Db4','4'),('C4','16'),('Bb3','16'),('Ab3','16'),('G3','16')],8:[('Bb3 G3','4'),('Ab3','8'),('skip','8')],
 9:[('C5','4'),('Bb4','4')],10:[('Eb5','4.'),('Db5','8')],11:[('C5','8'),('Eb5','8'),('Ab5','8'),('Bb5','8')],
 12:[('Eb5','4.'),('E5','8')],13:[('F5','4'),('Bb4','8.'),('C5','32'),('Db5','32')],14:[('Eb5','4'),('A4','4')],
 15:[('Db5','4'),('C5','16'),('Bb4','16'),('Ab4','16'),('G4','16')],16:[('Bb4','4'),('Ab4','8'),('rest','16.'),('C4','32')]}
for mi,items in main.items():stream(mi,1,items)
secondary=[
 'Ab3 Eb3 Ab3 Eb3 G3 Eb3 G3 Eb3',
 'Ab3 Eb3 Ab3 Eb3 Bb3 Eb3 Bb3 Eb3',
 'Ab3 Eb3 Bb3 Eb3 C4 Ab3 D4 Ab3',
 'G3 Bb3 G3 Bb3 G3 Bb3 G3 Bb3',
 'G3 Bb3 G3 Bb3 G3 Eb3 G3 Eb3',
 'Ab3 Eb3 Ab3 Eb3 Eb3 C3 Eb3 C3',
 'F3 Db3 F3 Db3 Db3 Db3 Db3 Db3',
 None,
 'C4 Eb4 C4 Eb4 Bb3 Eb4 Bb3 Eb4',
 'Eb4 Ab4 Eb4 Ab4 Eb4 Bb4 Eb4 Bb4',
 'Eb4 Ab4 Eb4 Bb4 Ab4 C5 Ab4 D5',
 'G4 Bb4 G4 Bb4 G4 Bb4 G4 Bb4',
 'G4 Bb4 G4 Bb4 G4 Eb4 G4 Eb4',
 'Ab4 Eb4 Ab4 Eb4 Eb4 C4 Eb4 C4',
 'F4 Db4 F4 Db4 Db4 Db4 Db4 Db4',
 None]
for mi,line in enumerate(secondary,1):
    if line is not None:stream(mi,1,[(p,'16')for p in line.split()])
stream(8,1,[(p,'16')for p in 'Db3 Eb3 Db3 Eb3'.split()]+[(p,'16',(3,2))for p in 'C3 Eb3 Ab3 C4 Eb4 Ab4'.split()])
stream(16,1,[(p,'16')for p in 'Db4 Eb4 Db4 Eb4'.split()]+[('C4','8'),('skip','8')])
bottom={1:[('Ab2','4'),('Db3','4')],2:[('C3','4'),('G2','4')],3:[('Ab2','8'),('G2','8'),('F2','8'),('F3','8')],
 4:[('Eb3','4'),('Eb2','4')],5:[('Db2','4'),('Db3','4')],6:[('C3','4'),('F2','4')],7:[('Bb1','4'),('Eb2','4')],
 8:[('Ab1','8'),('Ab2','8'),('Ab1','8'),('rest','8')]}
for mi,items in bottom.items():stream(mi,2,items)
# Simultaneous bass voices are transcribed in absolute register from the
# printed staff. Same-pitch shared noteheads count as two notated voice events.
for mi,line in {9:'Ab3 Eb3 Ab3 Eb3 G3 Eb3 G3 Eb3',10:'Ab3 Eb3 Ab3 Eb3 G3 Eb3 G3 Eb3',11:'Ab3 Eb3 G3 Eb3 F3 Ab2 F3 Ab2',
 12:'Eb2 G2 Bb2 Eb3 G3 Bb3 G3 Bb3',13:'Db2 G2 Bb2 Db3 G3 Bb3 G3 Db3',
 14:'C3 Eb3 C3 Eb3 C3 F3 C3 F3',15:'Db3 F3 Db3 F3 Bb2 Eb3 Bb2 Eb3'}.items():stream(mi,2,[(p,'16')for p in line.split()])
stream(9,2,[('Ab2','4'),('Db3','4')]);stream(10,2,[('C3','4'),('G2','4')]);stream(11,2,[(p,'8')for p in 'Ab2 G2 F2 F2'.split()])
stream(14,2,[('C3','4'),('F2','4')]);stream(15,2,[('Bb2','4'),('Eb2','4')])
stream(16,2,[(p,'16')for p in 'rest Eb3 G3 Eb3'.split()]+[('Ab3','8'),('rest','8')]);stream(16,2,[('Ab2','4.'),('rest','8')])
assert len(expected)==272 and sum(not e['rest']for e in expected)==267
reference={'work':'Beethoven Pathetique Op13 second movement Mutopia295','scope':'All16 bars on PDF page1:267 notated pitched voice events (includes shared unison noteheads) and5 rests; exact staff/onset/duration/type/dots/tuplet. Unique physical notehead count, beams, expressive marks and clef glyph shape not certified.',
 'method':'Explicit absolute source transcription of topmain/topsecondary/bottom, cross-checked against full PDF page and enlarged bass/tuplet crops; never constructed from recognition output.',
 'source_pdf_sha256':json.loads((out/'source.json').read_text())['sha256'],'events':expected,'reference_used_by_inference':False}
(ROOT/'reference/pathetique-adagio-page01-manual-author-source.json').write_text(json.dumps(reference,indent=2))
candidate=ROOT/'round12/pathetique-independent-test/page-01/source.candidate.musicxml';stats,ee=analyze(candidate)
fields=list(expected[0])
def normalize(e):
    pitch='rest'if e['rest']else e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
    return {**{k:e[k]for k in fields if k!='pitch'},'pitch':pitch}
observed=list(map(normalize,ee));count=lambda rows,ff:collections.Counter(tuple(e[k]for k in ff)for e in rows)
joint=count(expected,fields)&count(observed,fields);pf=['measure_index','staff','pitch','rest'];pitch=count(expected,pf)&count(observed,pf)
rf=[f for f in fields if f!='pitch'];rhythm=count(expected,rf)&count(observed,rf)
missing=[dict(zip(fields,e))for e in(count(expected,fields)-count(observed,fields)).elements()]
extra=[dict(zip(fields,e))for e in(count(observed,fields)-count(expected,fields)).elements()]
frozen=json.loads((out/'frozen-before-new-work.json').read_text());assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
schema().assertValid(__import__('lxml').etree.parse(str(candidate)));assert not stats['malformed']
manifest=json.loads((ROOT/'round12/pathetique-independent-test/manifest.json').read_text())
result={'work':reference['work'],'scope':reference['scope'],'independent_new_work_at_run':True,
 'frozen_code_model_font_files_unchanged':len(frozen),'source_pitched_voice_events':267,'recognized_pitched_events':stats['pitched_notes'],
 'pitch_staff_measure_multiset_matches':sum(v for k,v in pitch.items()if k[3]is False),
 'joint_pitch_staff_timing_type_ratio_matches':sum(v for k,v in joint.items()if k[fields.index('rest')]is False),
 'source_visible_notes_and_rests':272,'visible_rhythm_event_matches':sum(rhythm.values()),
 'missing_or_mistimed_events':missing,'extra_or_mistimed_events':extra,
 'whole_page_pitch_and_rhythm_pass':not missing and not extra,'all_postprocessor_changes':manifest['pages'][0]['changed_measures'],
 'remaining4_pdf_pages_tested':False,'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),
 'reference_used_by_inference':False,'general_goal_complete':False}
(out/'frozen-test-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
metadata=json.loads((out/'source.json').read_text());metadata.update(license='Public Domain',typesetter='Chris Sawer; 2011 updates Javier Ruiz-Alma',mutopia_id=295)
(out/'source.json').write_text(json.dumps(metadata,indent=2))
