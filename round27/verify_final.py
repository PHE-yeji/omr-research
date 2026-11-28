"""Freeze the source-column recovery after all real entrypoints finish."""
import hashlib,json,shutil,sys
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round9'))
from run_checks import schema
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
entry=load('round27/entrypoints/results.json');assert entry['all_expected_changes_only']and entry['five_other_pages_byte_identical']and entry['feature_off_new_page_byte_identical']
candidate=ROOT/'round27/entrypoints/new-page-on/page-04/source.candidate.musicxml';assert candidate.read_bytes()==(ROOT/'round27/clock-v1/candidate.musicxml').read_bytes();validator=schema()
for row in entry['rows']:validator.assertValid(etree.parse(row['candidate']))
manifest=load('round27/entrypoints/new-page-on/manifest.json')
for row in manifest['code']:assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
ctrl=load('round27/production-controls/results.json');assert ctrl['all_passed']and ctrl['passed']==ctrl['total']==18
reg=load('round27/old-regression/results.json');assert reg['completed']==reg['total']==33 and not any(r.get('error')or r.get('proposals')or not r['byte_identical']for r in reg['rows'])
reuse=load('round27/production-reuse-verification.json');assert reuse['same_inference_implementation_after_import_rename']and reuse['same_slash_reader_bytes']and reuse['production_plan_replay_pages']==33 and reuse['all_unchanged']
production_regression=load('round27/production-source-results.json');assert production_regression['all_actual_production_source_inference']and production_regression['completed']==33
for r in production_regression['rows']:validator.assertValid(etree.parse(r['candidate']))
native=load('round27/native-production/results.json');old=load('round26/native-production/results.json');actual=native['totals']['actual_playback']['candidate'];written=native['totals']['written_time_no_grace_control']['candidate'];assert actual['exact_matches']==230 and actual['complete_bars']==8 and written['exact_matches']==231 and written['complete_bars']==9
bar=native['rows'][0];assert bar['actual_playback']['candidate']['exact_pitch_time_duration_matches']==15 and bar['actual_playback']['candidate']['grace_sequence_equal']and bar['written_time_no_grace_control']['candidate']['timed_events_equal']
for i,(a,b)in enumerate(zip(old['rows'],native['rows'])):
    if i:assert a==b,'Another native measure changed'
fields=load('round27/entrypoints/new-page-on/page-evaluation.json')['local_field_comparisons'][1];assert fields['measures'][0]['complete_measure_pass']and fields['measures'][0]['exact_pitch_staff_time_type_ratio_matches']==17 and fields['observed_notes']==244
structure=load('round27/structure-verification.json');assert structure['other_ten_measure_exact_event_multisets_preserved']and structure['all_context_and_sound_markings_preserved']and structure['all_original_non_tuplet_note_markings_preserved']
common=load('round27/common-tempo-evaluation/results.json');assert all(r['exact_timed_matches']==231 and r['complete_timed_measures']==9 and r['rows'][0]['all_timed_equal']for r in common['rows'])
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt'];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(ROOT/'round27/production-frozen.json').write_text(json.dumps(frozen,indent=2))
first=load('round20/first-page-evaluation.json');frozen_candidate=first['local_field_comparisons'][1];assert hashlib.sha256(Path(frozen_candidate['candidate']).read_bytes()).hexdigest()==frozen_candidate['candidate_sha256']
result={'round':27,'date':'2026-11-12','scope':'post-reference development; not a new unseen test','candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'frozen_production_files':len(frozen),'source52_strict_fields':[17,17],'source52_written_no_grace_timed':[16,16],'source52_original_actual_timed':[15,16],'source52_common_tempo_control_timed':[16,16],'source52_common_tempo_control_speeds':[40,120],'source52_tempo_not_written_from_reference':True,'source52_grace_pitch_sequence_preserved':True,'source_grace_slash_recovered':True,'small_grace_original_notated_value_retained_not_independently_reclassified':True,'new_source_pitch':['A',1,4],'actual_chord_head_count':3,'mixed_group_ratio':[7,4],'ratio_basis':'two independent source columns; not claimed to be printed numeral','whole_page_actual':actual,'whole_page_written_control':written,'whole_page_common_tempo_control':[{k:v for k,v in r.items()if k!='rows'}for r in common['rows']],'whole_page_strict_fields':[fields['exact_pitch_staff_time_type_ratio_matches'],244],'observed_notes':244,'source_notes':244,'timed_output':237,'grace_output':7,'same_count_not_claimed_as_all_notes_correct':True,'other_ten_native_measures_preserved':True,'source_image_controls':[18,18],'source_inference_regression_pages':33,'production_identical_implementation_and_plan_replay':reuse,'full_entrypoints':entry,'structure':structure,'original_frozen_first_failure_candidate_sha_preserved':True,'new_option':'--source-anchor-clock','inference_reads_reference':False,'free_cadenza_fixed_performance_duration_claimed':False,'whole_page_pass':False,'unresolved_octave_notes':4,'general_goal_complete':False,'remaining':'printed59 four octave ambiguities; printed60 missing arpeggio notation; missing source tempo and full expressions; new frozen unseen validation'}
result['production_source_inference_regression_pages']=33;result['production_source_inference_all_unchanged']=True
result['remaining']='printed59 four octave ambiguities; printed60 incomplete arpeggio chord member annotation (isolated prototype only); missing source tempo and full expressions; new frozen unseen validation'
(ROOT/'round27/final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['full_entrypoints','structure','production_identical_implementation_and_plan_replay']},indent=2))
code=ROOT/'round27/code';code.mkdir(exist_ok=True)
for p in [ROOT/'run_free_cadenza.py']+sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py')):
    target=code/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
