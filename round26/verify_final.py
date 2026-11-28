"""Freeze complete source-clock integration once all scheduled checks end."""
import hashlib,json,shutil,sys
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round9'))
from run_checks import schema
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
entry=load('round26/entrypoints/results.json');assert entry['all_expected_changes_only']and entry['five_other_pages_byte_identical']and entry['feature_off_new_page_byte_identical']
candidate=ROOT/'round26/entrypoints/new-page-on/page-04/source.candidate.musicxml';assert candidate.read_bytes()==(ROOT/'round26/clock-v1/candidate.musicxml').read_bytes();validator=schema()
for r in entry['rows']:validator.assertValid(etree.parse(r['candidate']))
manifest=load('round26/entrypoints/new-page-on/manifest.json')
for r in manifest['code']:assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
reg=load('round26/production-old-regression/results.json');assert reg['completed']==reg['total']==33
for row in reg['rows']:
    assert not row.get('error')and row['proposals']==row['applied']==0 and row['byte_identical'],row
    validator.assertValid(etree.parse(row['candidate']))
prior=load('round26/prior-clock-regression/results.json');assert prior['completed']==prior['total']==33 and not any(r.get('error')or r.get('proposals')for r in prior['rows'])
ctrl=load('round26/production-controls/results.json');symbols=load('round26/symbol-controls/results.json');pc=load('round26/prior-clock-controls/results.json');pi=load('round26/prior-clock-invariance/results.json')
assert ctrl['all_passed']and ctrl['passed']==17 and symbols['all_passed']and symbols['passed']==11 and pc['all_passed']and pi['all_passed']
native=load('round26/native-production/results.json');old=load('round25/native-production/results.json');actual=native['totals']['actual_playback']['candidate'];written=native['totals']['written_time_no_grace_control']['candidate'];assert actual['exact_matches']==217 and actual['complete_bars']==8 and written['exact_matches']==218
bar=native['rows'][4]['actual_playback']['candidate'];assert bar['timed_events_equal']and bar['grace_sequence_equal']and bar['expected_timed_notes']==18
for i,(a,b)in enumerate(zip(old['rows'],native['rows'])):
    if i!=4:assert a==b,'Other native measure changed'
field=load('round26/entrypoints/new-page-on/page-evaluation.json')['local_field_comparisons'][1];assert field['measures'][4]['complete_measure_pass']and field['measures'][4]['exact_pitch_staff_time_type_ratio_matches']==22
structure=load('round26/structure-verification.json');assert structure['other_ten_measure_exact_event_multisets_preserved']and structure['all_non_note_score_markings_preserved']and structure['non_tuplet_note_markings_preserved']
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt'];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(ROOT/'round26/production-frozen.json').write_text(json.dumps(frozen,indent=2))
result={'round':26,'date':'2026-11-12','scope':'post-reference development; not a new unseen test','candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'frozen_production_files':len(frozen),'source56_strict_fields':[22,22],'source56_native_timed':[18,18],'source56_grace_sequence':[67,68,67,68],'source56_timed_and_grace_sequence_complete':True,'source56_small_note_onsets_source_scheduled':True,'source56_whole_expression_certified':False,'whole_page_actual':actual,'whole_page_written_control':written,'whole_page_strict_fields':[field['exact_pitch_staff_time_type_ratio_matches'],244],'observed_notes':field['observed_notes'],'source_notes':244,'timed_output':236,'grace_output':7,'other_ten_native_measures_preserved':True,'production_image_clock_controls':[17,17],'symbol_and_flag_controls':[11,11],'prior_clock_controls':[pc['passed'],pc['total']],'prior_clock_invariance':[pi['passed'],pi['total']],'source_polyphony_regression33_no_proposals_and_byte_identical':True,'changed_flag_reader_prior_clock_regression33_no_proposals':True,'full_entrypoints':entry,'structure':structure,'new_option':'--source-polyphonic-clock','inference_reads_reference':False,'free_cadenza_fixed_performance_duration_claimed':False,'whole_page_pass':False,'unresolved_octave_notes':4,'general_goal_complete':False,'remaining':'printed52 omission/time; printed59 octave ambiguity; printed60 arpeggio playback; whole-score expressions and new frozen unseen validation'}
(ROOT/'round26/final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['full_entrypoints','structure']},indent=2))
code=ROOT/'round26/code';code.mkdir(exist_ok=True)
for p in [ROOT/'run_free_cadenza.py']+sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py')):
    target=code/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
