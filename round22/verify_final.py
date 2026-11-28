"""Final evidence checks at the actual integrated entry-point boundary."""
import collections,hashlib,json,sys
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT/'scripts')]
from run_checks import schema
from xml_events import analyze
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
candidate=ROOT/'round22/runner-page04/page-04/source.candidate.musicxml';schema().assertValid(etree.parse(str(candidate)))
assert candidate.read_bytes()==(ROOT/'round22/clock-v1/candidate.musicxml').read_bytes()
_,previous=analyze(ROOT/'round21/runner-page04-final/page-04/source.candidate.musicxml');_,actual=analyze(candidate)
counter=lambda ee:collections.Counter(json.dumps(e,sort_keys=True)for e in ee if e['measure_index']!=7)
assert counter(previous)==counter(actual)
native=load('round22/native-production/results.json');before=load('round21/native-production/results.json');first=load('round20/native-first/results.json');field=load('round22/runner-page04/page-evaluation.json')['local_field_comparisons'][1]
assert native['rows'][6]['actual_playback']['candidate']['timed_events_equal']and native['rows'][6]['actual_playback']['candidate']['exact_pitch_time_duration_matches']==23
assert native['rows'][5]['actual_playback']['candidate']['timed_events_equal'];assert field['measures'][6]['complete_measure_pass']
controls=load('round22/production-controls/results.json');invariance=load('round22/production-invariance/results.json');insert=load('round22/inserted-accidental/results.json');reg=load('round22/production-old-regression/results.json');old=load('round22/old-regression/results.json');entry=load('round22/entrypoint-regression/results.json')
assert controls['all_passed']and invariance['all_passed']and insert['inserted_genuine_natural_prevents_inheriting_old_pitch']
assert reg['completed']==reg['total']==33 and all(not r.get('proposals')and not r.get('error')for r in reg['rows'])
assert old['completed']==old['total']==33 and all(not r.get('proposals')and not r.get('error')for r in old['rows'])
assert entry['all_byte_identical']
paths=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in paths];(ROOT/'round22/production-frozen.json').write_text(json.dumps(frozen,indent=2))
plan=load('round22/runner-page04/page-04/source-attack-clock-plan.json');proposal=plan['proposals'][0]
result={'date':'2026-11-12','type':'post-reference development, not a new blind test','candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'new_optional_flag':'--source-attack-clock','source_label':58,'local_measure':7,'baseline_notes':21,'source_and_output_notes':23,'recovered_notes':len(proposal['recovered_heads']),'strict_note_fields':[23,23],'independent_native_actual':[23,23],'previous_native_actual':[2,23],'source_57_preserved_and_complete':[34,34],'other_ten_measures_exact_events_preserved':True,'whole_page_initial_actual':first['totals']['actual_playback']['candidate'],'whole_page_previous_actual':before['totals']['actual_playback']['candidate'],'whole_page_current_actual':native['totals']['actual_playback']['candidate'],'whole_page_current_written_control':native['totals']['written_time_no_grace_control']['candidate'],'whole_page_strict_fields':[field['exact_pitch_staff_time_type_ratio_matches'],244],'whole_page_source_notes':244,'whole_page_observed_notes':field['observed_notes'],'actual_pixel_controls':[controls['passed'],controls['total']],'invariance_and_recovery_controls':[invariance['passed'],invariance['total']],'insert_real_accidental_control':True,'old_pages_source_redetected_and_production_scheduler_checked':[33,33],'old_pages_no_new_proposals':True,'full_prior_entrypoint_outputs_byte_identical':entry['rows'],'production_code_frozen_files':len(frozen),'whole_page_pass':False,'octave_scope_ownership_globally_certified':False,'full_slurs_ties_expression_certified':False,'general_goal_complete':False}
(ROOT/'round22/final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
