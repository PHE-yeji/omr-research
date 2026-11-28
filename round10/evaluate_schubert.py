"""Evaluation-only explicit full first-page transcription, never inference."""
import collections,hashlib,json,sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
out=ROOT/'round10/new-work';candidate=ROOT/'round10/schubert-independent-test/page-01/source.candidate.musicxml'
# Absolute source reading cross-checked against the typesetter's Italian
# LilyPond source hautBB, basAB, basBB. No generated output is used below.
right=[
 'G5 Bb5 Ab5 G5 F5 Eb5 D5 C5 Bb4',
 'Ab4 G4 F4 Eb4 D4 C4 Bb3 C4 D4',
 'Eb4 D4 Eb4 E4 D#4 E4 F4 E4 F4',
 'F#4 E#4 F#4 G4 F#4 G4 Ab4 G4 Ab4',
 'G4 Bb4 Ab4 G4 Ab4 Bb4 C5 D5 Eb5',
 'F5 C6 Bb5 Ab5 G5 F5 Eb5 D5 C5',
 'Bb4 F5 Eb5 D5 C5 Bb4 Ab4 G4 F4',
 'Eb4 F4 G4 Ab4 Bb4 C5 D5 Eb5 F5',
 'G5 Bb5 Ab5 G5 F5 Eb5 D5 C5 Bb4',
 'Ab4 G4 F4 Eb4 D4 C4 Bb3 C4 D4',
 'Eb4 D4 Eb4 E4 D#4 E4 F4 E4 F4',
 'F#4 E#4 F#4 G4 F#4 G4 Ab4 G4 Ab4',
 'G4 Bb4 Ab4 G4 Ab4 Bb4 C5 D5 Eb5',
 'F5 C6 Bb5 Ab5 G5 F5 Eb5 D5 C5',
 'D5 F5 Eb5 D5 Eb5 F5 G5 Ab5 Bb5',
 'Eb5 F5 G5 Ab5 Bb5 C6 D6 Eb6 F6',
 'G6 Bb6 Ab6 G6 F6 Eb6 D6 C6 Bb5',
 'Ab5 G5 F5 Eb5 D5 C5 Bb4 C5 D5',
 'Eb5 D5 Eb5 E5 D#5 E5 F5 E5 F5']
lower_bass=['Eb3','F3','G3','D3','Eb3',None,None,None,'Eb3','F3','G3','D3','Eb3',None,None,None,'Eb3','F3','G3']
chords={6:('Ab2','Ab3 C4'),7:('Bb2','Ab3 Bb3 D4'),8:('Eb3','G3 Bb3 Eb4'),14:('Ab2','Ab3 C4'),15:('Bb2','Ab3 Bb3 D4'),16:('Eb3','G3 Bb3 Eb4')}
expected=[]
def add(mi,staff,onset,duration,pitch,type,dots=0,ratio=None):
    expected.append({'measure_index':mi,'staff':str(staff),'onset':str(Fraction(onset)),'duration':str(Fraction(duration)),
      'pitch':pitch,'rest':pitch=='rest','type':type,'dots':dots,'actual_notes':str(ratio[0])if ratio else None,'normal_notes':str(ratio[1])if ratio else None})
add(1,1,0,1,'Bb5','quarter');add(1,2,0,1,'rest','quarter')
for m,line in enumerate(right,1):
    assert len(line.split())==9
    for i,p in enumerate(line.split()):add(m+1,1,Fraction(i,3),Fraction(1,3),p,'eighth',ratio=(3,2))
    if lower_bass[m-1]:
        add(m+1,2,0,3,lower_bass[m-1],'half',1);add(m+1,2,0,1,'rest','quarter');add(m+1,2,1,2,'Bb3','half')
    else:
        bass,cc=chords[m];add(m+1,2,0,1,bass,'quarter')
        for p in cc.split():add(m+1,2,1,2,p,'half')
reference={'scope':'Every visible note and rest on PDF page1: pickup plus19 complete bars; pitch, physical staff, onset, exact duration, written type/dots and triplet ratio. Dynamics/slurs/engraving not graded.',
 'source_pdf_sha256':json.loads((out/'source.json').read_text())['sha256'],
 'method':'Explicit absolute-pitch transcription from PDF with author source hautBB lines330-355 and basAB/basBB as evaluation-only cross-check; not generated from recognized notes.',
 'events':expected,'reference_used_for_inference':False}
(ROOT/'reference/schubert-op90-no2-page01-manual-author-source.json').write_text(json.dumps(reference,indent=2))
stats,events=analyze(candidate)
def normalize(e):
    pitch='rest'if e['rest']else e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
    return {**{k:e[k]for k in ['measure_index','staff','onset','duration','rest','type','dots','actual_notes','normal_notes']},'pitch':pitch}
observed=list(map(normalize,events));pitch_errors=[];rhythm_errors=[];pitch_matched=0;timing_matched=0
all_fields=list(expected[0]);rhythm_fields=[k for k in all_fields if k!='pitch']
for mi in range(1,21):
    for staff in ['1','2']:
        a=[x for x in expected if x['measure_index']==mi and x['staff']==staff]
        b=[x for x in observed if x['measure_index']==mi and x['staff']==staff]
        key=lambda x:tuple(str(x[k])for k in rhythm_fields)
        aa=collections.defaultdict(list);bb=collections.defaultdict(list)
        for x in a:aa[key(x)].append(x['pitch'])
        for x in b:bb[key(x)].append(x['pitch'])
        for k in set(aa)|set(bb):
            timing_matched+=min(len(aa[k]),len(bb[k]))
            if len(aa[k])!=len(bb[k]):rhythm_errors.append({'measure_index':mi,'staff':staff,'rhythm':dict(zip(rhythm_fields,k)),'expected':aa[k],'observed':bb[k]})
            ea=collections.Counter(aa[k]);ob=collections.Counter(bb[k]);matched=ea&ob
            pitch_matched+=sum(n for p,n in matched.items()if p!='rest')
            missing=list((ea-ob).elements());extra=list((ob-ea).elements())
            if missing or extra:pitch_errors.append({'measure_index':mi,'printed_bar':mi-1,'staff':staff,'onset':k[rhythm_fields.index('onset')],'expected':missing,'observed':extra})
assert len(expected)==234 and sum(not e['rest']for e in expected)==220
schema().assertValid(__import__('lxml').etree.parse(str(candidate)));assert not stats['malformed']
frozen=json.loads((out/'frozen-before-new-work.json').read_text())
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
manifest=json.loads((ROOT/'round10/schubert-independent-test/manifest.json').read_text())
baseline=ROOT/'round10/schubert-independent-test/baseline/page-01/source.musicxml'
_,base_events=analyze(baseline)
result={'work':'Schubert Impromptu Op90 No2 D899','independent_new_work_at_run':True,'frozen_files_unchanged':len(frozen),
 'scope':reference['scope'],'expected_visible_pitched_notes':220,'observed_pitched_notes':stats['pitched_notes'],
 'exact_pitch_staff_onset_duration_type_ratio_matches':pitch_matched,'pitch_errors':pitch_errors,
 'visible_notes_and_rests_expected':len(expected),'visible_rhythm_event_matches':timing_matched,'rhythm_errors':rhythm_errors,
 'first_full_measure_all11_pitches_and12_rhythm_events_pass':not any(x['measure_index']==2 for x in pitch_errors+rhythm_errors),
 'entire_page_pitch_and_rhythm_pass':not pitch_errors and not rhythm_errors,
 'new_repair_layer_changed_measures':manifest['pages'][0]['changed_measures'],
 'baseline_and_candidate_pitch_rhythm_events_identical':[{k:v for k,v in e.items()if k!='accidental'}for e in events]==[{k:v for k,v in e.items()if k!='accidental'}for e in base_events],
 'normalizer_accidental_display_changes':sum(a.get('accidental')!=b.get('accidental')for a,b in zip(events,base_events)),
 'source_sharp_misread_twice':{'expected':'E#4','observed':'E4','printed_bars':[4,12]},
 'dynamics_slurs_engraving_verified':False,'other12_pdf_pages_tested':False,
 'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'reference_used_for_inference':False,'general_goal_complete':False}
(out/'frozen-test-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
