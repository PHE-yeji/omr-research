"""Evaluation-only source transcription, PDF page1 bars1-14.

Read from Mutopia998 source ptrha/ptrh/ptrhb/strha and ptlha/ptlh/ptlhb/stlha,
cross-checked against the original PDF. The OMR never reads these answers.
"""
import collections,hashlib,json,sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
from lxml import etree
out=ROOT/'round13/new-work';expected=[]
types={1:'whole',2:'half',4:'quarter',8:'eighth',16:'16th'}
def bar(mi,staff,items):
    onset=Fraction(0)
    for pitch,written in items:
        denom=int(written.rstrip('.'));dots=len(written)-len(written.rstrip('.'));base=Fraction(4,denom)
        duration=sum(base/Fraction(2**i)for i in range(dots+1))
        for p in pitch.split():expected.append({'measure_index':mi,'staff':str(staff),'onset':str(onset),'duration':str(duration),
            'pitch':p,'rest':p=='rest','type':types[denom],'dots':dots,'actual_notes':None,'normal_notes':None})
        onset+=duration
    assert onset==4,(mi,staff,onset)
def plain(line,value):return[(p,value)for p in line.split()]
bar(1,1,[('C5','2'),('E5','4'),('G5','4')])
bar(2,1,[('B4','4.'),('C5','16'),('D5','16'),('C5','4'),('rest','4')])
bar(3,1,[('A5','2'),('G5','4'),('C6','4')])
bar(4,1,[('G5','4'),('F5','8'),('E5','16'),('F5','16'),('E5','4'),('rest','4')])
for mi,line in {
 5:'A4 B4 C5 D5 E5 F5 G5 A5 G5 F5 E5 D5 C5 B4 A4',
 6:'G4 A4 B4 C5 D5 E5 F5 G5 F5 E5 D5 C5 B4 A4 G4',
 7:'F4 G4 A4 B4 C5 D5 E5 F5 E5 D5 C5 B4 A4 G4 F4',
 8:'E4 F4 G4 A4 B4 C5 D5 E5 D5 C5 B4 A4 G4 F4 E4',
 9:'D4 E4 F4 G4 A4 B4 C#5 D5 A4 B4 C#5 D5 E5 F5 G5'}.items():
    pp=line.split();bar(mi,1,[(pp[0],'8')]+[(p,'16')for p in pp[1:]])
bar(10,1,plain('A5 B5 C6 B5 A5 G5 F5 E5 F5 G5 A5 G5 F5 E5 D5 C5','16'))
bar(11,1,plain('B4 G5 E5 C5 D5 G5 E5 C5','8'))
bar(12,1,[('D5','4'),('B4 D5 G5','4'),('G4','4'),('rest','4')])
bar(13,1,[('rest','1')])
bar(14,1,[('D6','8'),('B5','8'),('G5','4.'),('A5','16'),('B5','16'),('A5','8'),('G5','8')])
for mi,line in {1:'C4 G4 E4 G4 C4 G4 E4 G4',2:'D4 G4 F4 G4 C4 G4 E4 G4',
 3:'C4 A4 F4 A4 C4 G4 E4 G4',4:'B3 G4 D4 G4 C4 G4 E4 G4'}.items():bar(mi,2,plain(line,'8'))
bar(5,2,[('F4','4'),('rest','4'),('rest','4'),('F3 C4','4')])
bar(6,2,[('E3 C4','4'),('rest','4'),('rest','4'),('E3 C4','4')])
bar(7,2,[('D3 C4','4'),('rest','4'),('rest','4'),('D3 B3','4')])
bar(8,2,[('C3 C4','4'),('rest','4'),('rest','4'),('C3 E3','4')])
bar(9,2,[('F3 A3','1')])
bar(10,2,[('F3','4.'),('G3','8'),('A3','4.'),('F#3','8')])
bar(11,2,plain('G2 B2 D3 G3 G2 C3 E3 G3 G2 B2 D3 G3 G2 C3 E3 G3','16'))
bar(12,2,plain('G2 G3 G2 rest','4'))
bar(13,2,plain('C#4 D4 C#4 D4 C#4 D4 C#4 D4 C4 D4 C4 D4 C4 D4 C4 D4','16'))
bar(14,2,plain('B3 D4 B3 D4 B3 D4 B3 D4 B3 D4 B3 D4 B3 D4 B3 D4','16'))
assert len(expected)==243 and sum(not e['rest']for e in expected)==230
ref={'work':'Mozart K545 first movement Mutopia998 Alejandro Sierra 2013','license':'CC BY-SA 3.0',
 'scope':'All14 printed bars of PDF page1;230 pitched voice events and13 rests. Staff, pitch, exact onset/duration, type/dots/ratio. Articulation, ties/slurs, dynamics, fingering and beam engraving not certified.',
 'source_pdf_sha256':json.loads((out/'source.json').read_text())['sha256'],
 'method':'Explicit absolute transcription of author ptrha/ptrh/ptrhb/strha and ptlha/ptlh/ptlhb/stlha; original full page cross-check, including bass clef change and natural/cancellation signs.',
 'reference_used_by_inference':False,'events':expected}
(ROOT/'reference/mozart-k545-page01-manual-author-source.json').write_text(json.dumps(ref,indent=2))
candidate=ROOT/'round13/mozart-independent-test/page-01/source.candidate.musicxml';stats,events=analyze(candidate);fields=list(expected[0])
def norm(e):
    p='rest'if e['rest']else e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
    return {**{k:e[k]for k in fields if k!='pitch'},'pitch':p}
observed=list(map(norm,events));count=lambda rows,keys:collections.Counter(tuple(r[k]for k in keys)for r in rows)
joint=count(expected,fields)&count(observed,fields);pk=['measure_index','staff','pitch','rest'];pitch=count(expected,pk)&count(observed,pk)
missing=[dict(zip(fields,r))for r in(count(expected,fields)-count(observed,fields)).elements()]
extra=[dict(zip(fields,r))for r in(count(observed,fields)-count(expected,fields)).elements()]
frozen=json.loads((out/'frozen-before-new-work.json').read_text());assert all(hashlib.sha256(Path(f['path']).read_bytes()).hexdigest()==f['sha256']for f in frozen)
schema().assertValid(etree.parse(str(candidate)));assert not stats['malformed']
manifest=json.loads((ROOT/'round13/mozart-independent-test/manifest.json').read_text())
result={'work':ref['work'],'scope':ref['scope'],'independent_new_work_at_run':True,'frozen_files_unchanged':len(frozen),
 'source_pitched_voice_events':230,'recognized_pitched_events':stats['pitched_notes'],
 'pitch_staff_measure_matches':sum(v for k,v in pitch.items()if not k[-1]),
 'joint_pitch_staff_rhythm_matches':sum(v for k,v in joint.items()if not k[fields.index('rest')]),
 'source_notes_and_rests':243,'joint_notes_and_rests_matches':sum(joint.values()),
 'whole_page_pitch_rhythm_pass':not missing and not extra,'missing':missing,'extra':extra,
 'semantic_changed_measures':manifest['pages'][0]['changed_measures'],'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),
 'other4_pages_tested':False,'reference_used_by_inference':False,'general_goal_complete':False}
(out/'frozen-test-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in['missing','extra']},indent=2))
source=json.loads((out/'source.json').read_text());source.update(license='CC BY-SA 3.0',typesetter='Alejandro Sierra',mutopia_id=998,author_source_url='https://www.mutopiaproject.org/ftp/MozartWA/KV545/K545-1/K545-1.ly');(out/'source.json').write_text(json.dumps(source,indent=2))
