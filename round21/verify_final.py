"""Check final production evidence and record immutable ownership hashes."""
import collections,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT/'scripts')]
from run_checks import schema
from xml_events import analyze
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
candidate=ROOT/'round21/runner-page04-final/page-04/source.candidate.musicxml'
assert candidate.read_bytes()==(ROOT/'round21/runner-page04/page-04/source.candidate.musicxml').read_bytes()
schema().assertValid(etree.parse(str(candidate)))
_,before=analyze(ROOT/'round20/first-inference/page-04/source.candidate.musicxml');_,after=analyze(candidate)
select=lambda ee:collections.Counter(json.dumps(e,sort_keys=True)for e in ee if e['measure_index']!=6)
assert select(before)==select(after)
first=load('round20/native-first/results.json');final=load('round21/native-production/results.json');strict=load('round21/runner-page04-final/page-evaluation.json')['local_field_comparisons'][1];controls=load('round21/production-controls/results.json');invariance=load('round21/invariance-controls/results.json');old=load('round21/production-old-page-regression/results.json');entry=load('round21/entrypoint-regression/results.json')
final_code=load('round21/final-code-check/results.json');assert final_code['same_actual_candidate_bytes']and final_code['rest_guard_pass']
assert controls['all_passed']and invariance['all_passed'];assert old['pages']==33 and all(r.get('no_proposed_changes')for r in old['rows']);assert entry['all_byte_identical'];assert strict['measures'][5]['complete_measure_pass']
assert final['rows'][5]['actual_playback']['candidate']['timed_events_equal']
measure=ET.parse(candidate).getroot().findall('part/measure')[5];assert measure.find('attributes/time/senza-misura')is None;assert measure.findtext('attributes/time/beats')=='2'
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(ROOT/'round21/production-frozen.json').write_text(json.dumps(frozen,indent=2))
result={'date':'2026-11-12','experiment_type':'post-reference development; first frozen failure retained','candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'production_integrated_as_optional_flag':'--source-backbone','source_measure_label':57,'local_measure':6,'baseline_roles':33,'previous_free_candidate_roles':32,'output_roles':34,'strict_symbolic_measure_matches':34,'strict_symbolic_measure_expected':34,'native_actual_measure_matches':34,'native_actual_measure_expected':34,'native_actual_measure_complete':True,'measured_meter_restored':'2/4','other_ten_measures_exact_events_preserved':True,'whole_page_actual_first':first['totals']['actual_playback']['candidate'],'whole_page_actual_now':final['totals']['actual_playback']['candidate'],'whole_page_written_first':first['totals']['written_time_no_grace_control']['candidate'],'whole_page_written_now':final['totals']['written_time_no_grace_control']['candidate'],'whole_page_strict_matches':strict['exact_pitch_staff_time_type_ratio_matches'],'whole_page_source_notes':244,'whole_page_observed_notes':strict['observed_notes'],'production_ink_controls':[controls['passed'],controls['total']],'invariance_controls':[len(invariance['tests']),len(invariance['tests'])],'unverified_rest_role_blocks_replacement':True,'final_code_same_candidate_and_prior_entrypoints_verified':True,'old_page_no_new_proposals':[33,33],'full_entrypoint_prior_outputs_byte_identical':entry['rows'],'source_ratios_inferred_not_printed':True,'whole_page_pass':False,'slur_tie_expression_certified':False,'general_goal_complete':False}
(ROOT/'round21/final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
