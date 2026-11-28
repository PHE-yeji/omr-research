"""Complete arpeggio integration and a separately frozen new-work failure."""
import hashlib,json,shutil,sys
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round9'))
from run_checks import schema
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
entry=load('round28/entrypoints/results.json');assert entry['complete_runs']==9 and entry['all_expected_changes_only'];validator=schema()
for row in entry['rows']:validator.assertValid(etree.parse(row['candidate']))
candidate=ROOT/'round28/entrypoints/new-page-on/page-04/source.candidate.musicxml';assert candidate.read_bytes()==(ROOT/'round27/arpeggio-prototype/candidate.musicxml').read_bytes()
manifest=load('round28/entrypoints/new-page-on/manifest.json')
for r in manifest['code']:assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
ctrl=load('round28/production-controls/results.json');assert ctrl['all_passed']and ctrl['passed']==ctrl['total']==16
reuse=load('round28/production-reuse-verification.json');assert reuse['production_source_inference_pages']==33 and reuse['unchanged_pages']==31 and reuse['source_reviewed_changed_chords']==2 and reuse['all33_match_prior_verified_prototype']
native=load('round28/native-production/results.json');old=load('round27/native-production/results.json');actual=native['totals']['actual_playback']['candidate'];written=native['totals']['written_time_no_grace_control']['candidate'];assert actual['exact_matches']==232 and actual['complete_bars']==9 and written['exact_matches']==233 and written['complete_bars']==10
bar=native['rows'][8]['actual_playback']['candidate'];assert bar['timed_events_equal']and bar['exact_pitch_time_duration_matches']==28
for i,(a,b)in enumerate(zip(old['rows'],native['rows'])):
    if i!=8:assert a==b
common=load('round28/common-tempo-evaluation/results.json');assert all(r['exact_timed_matches']==233 and r['complete_timed_measures']==10 for r in common['rows'])
unseen=load('round28/unseen-op62/first-inference-frozen-result.json');ue=load('round28/unseen-op62/first-page-evaluation.json');un=load('round28/unseen-op62/native-first-results.json');assert ue['comparisons'][1]['source_notes']==ue['comparisons'][1]['observed_notes']==155 and ue['comparisons'][1]['strict_matches']==143 and un['totals']['actual_playback']['candidate']['exact_matches']==143 and not un['full_page_pass']
assert hashlib.sha256(Path(unseen['candidate']).read_bytes()).hexdigest()==unseen['candidate_sha256'];uf=load('round28/unseen-op62/frozen-before-acquisition.json');assert len(uf)==131
for row in uf:assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
intake=load('round28/unseen-op62/reference-intake.json');assert intake['after_first_inference_completed']and intake['acquired_file_mtime_utc']>unseen['completed_utc'];validator.assertValid(etree.parse(unseen['candidate']))
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt'];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(ROOT/'round28/production-frozen.json').write_text(json.dumps(frozen,indent=2))
result={'round':28,'date':'2026-11-12','candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'frozen_production_files':len(frozen),'new_option':'--source-arpeggios','source60_complete_native_timed':[28,28],'source60_only_new_arpeggio_members':2,'no_numeric_arpeggio_delay_written':True,'all_symbolic_note_fields_preserved':True,'whole_development_page_actual':actual,'whole_development_page_written_control':written,'whole_development_page_common_tempo_control':[{k:v for k,v in r.items()if k!='rows'}for r in common['rows']],'development_scope':'post-reference development; not an unseen success','source_pixel_and_state_controls':[16,16],'production_source_inference_pages':33,'unchanged_pages':31,'other_source_reviewed_chords_fixed':2,'full_entrypoints':entry,'new_unseen_test':{'work':'Chopin Nocturne Op62No1','pdf_page':6,'source_labels':[86,94],'frozen_files':131,'first_candidate':unseen['candidate'],'first_candidate_sha256':unseen['candidate_sha256'],'reference_only_after_inference_finished':True,'all_frozen_files_unchanged':True,'source_and_observed_notes':[155,155],'strict_fields':[143,155],'native_actual':un['totals']['actual_playback']['candidate'],'whole_page_pass':False,'unmatched_events':12,'diagnosis':'source octave proposals exist, blocked by one tiny false segmentation head on beam corner; first output not changed','development_correction_not_claimed':True},'whole_development_page_pass':False,'unresolved_previous_octave_notes':4,'whole_score_expression_certified':False,'general_goal_complete':False}
(ROOT/'round28/final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='full_entrypoints'},indent=2))
code=ROOT/'round28/code';code.mkdir(exist_ok=True)
for p in [ROOT/'run_free_cadenza.py']+sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py')):
    target=code/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
