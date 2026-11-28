"""Verify production held-stem correction and all completed regression runs."""
import collections,hashlib,json,shutil,sys
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from xml_events import analyze
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
entry=load('round25/entrypoints/results.json');assert entry['all_expected_changes_only']and entry['five_other_pages_byte_identical']and entry['feature_off_new_page_byte_identical']
candidate=ROOT/'round25/entrypoints/new-page-on/page-04/source.candidate.musicxml';assert candidate.read_bytes()==(ROOT/'round25/roles-v1/candidate.musicxml').read_bytes()
manifest=load('round25/entrypoints/new-page-on/manifest.json')
for row in manifest['code']:assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
validator=schema()
for row in entry['rows']:validator.assertValid(etree.parse(row['candidate']))
ctrl=load('round25/production-role-controls/results.json');assert ctrl['all_passed']and ctrl['passed']==ctrl['total']==15
reg=load('round25/production-old-regression/results.json');assert reg['completed']==reg['total']==33
for row in reg['rows']:
    assert not row.get('error')and row['byte_identical']and row['proposals']==row['applied']==0,row
    validator.assertValid(etree.parse(row['candidate']))
structure=load('round25/structure-verification.json');assert structure['all_other_exact_events_preserved']and structure['all_direction_attributes_barline_print_harmony_preserved']
native=load('round25/native-production/results.json');assert native['totals']['actual_playback']['candidate']['exact_matches']==205 and native['totals']['actual_playback']['candidate']['complete_bars']==7
assert native['totals']['written_time_no_grace_control']['candidate']['exact_matches']==206
assert native['rows'][3]['actual_playback']['candidate']['timed_events_equal']and native['rows'][3]['actual_playback']['candidate']['exact_pitch_time_duration_matches']==15
prior=load('round24/native-production/results.json')
for i,(a,b)in enumerate(zip(prior['rows'],native['rows'])):
    if i!=3:assert a==b,'Another measure changed in independent importer'
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(ROOT/'round25/production-frozen.json').write_text(json.dumps(frozen,indent=2))
audit=load('round25/entrypoints/new-page-on/page-04/source-stem-roles-audit.json');assert len(audit['changes'])==1
field=load('round25/entrypoints/new-page-on/page-evaluation.json')['local_field_comparisons'][1]
result={'round':25,'date':'2026-11-12','scope':'post-reference development; not a new unseen test','candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'frozen_production_files':len(frozen),'actual_source_role_changes':1,'changed_source_measure':55,'local_measure':4,'source55_complete':[15,15],'change':{k:audit['changes'][0][k]for k in ['pitch','onset','old_duration','new_duration','new_type','voice','new_voice']},'whole_page_actual':native['totals']['actual_playback']['candidate'],'whole_page_written_control':native['totals']['written_time_no_grace_control']['candidate'],'strict_fields':[field['exact_pitch_staff_time_type_ratio_matches'],244],'observed_notes':field['observed_notes'],'source_notes':244,'other_ten_native_measures_unchanged':True,'other_symbolic_events_unchanged':True,'score_markings_preserved':True,'production_source_controls':[15,15],'production33_no_proposals_and_byte_identical':True,'full_entrypoint_tests':entry,'previous_other_score_two_pitch_corrections_preserved':True,'all_xsd_valid':True,'reference_used_for_inference':False,'new_option':'--source-stem-roles','unresolved_octave_notes':4,'whole_page_pass':False,'general_goal_complete':False,'free_cadenza_fixed_duration_claimed':False}
(ROOT/'round25/final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='full_entrypoint_tests'},indent=2))
code=ROOT/'round25/code';code.mkdir(exist_ok=True)
for p in [ROOT/'run_free_cadenza.py']+sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py')):
    target=code/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
