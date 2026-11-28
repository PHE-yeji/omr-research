"""Verify source octave repair, unchanged controls and the new frozen failure."""
import ast,hashlib,json,shutil,sys
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round9'))
from run_checks import schema
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
current=(ROOT/'rhythm/source_closed_octave_transfer.py').read_text(encoding='utf-8');earlier=(ROOT/'round29/source-transfer-before-presentation-fix.py').read_text(encoding='utf-8')
class RemoveRepeatNormalizer(ast.NodeTransformer):
    def visit_Expr(self,node):
        if isinstance(node.value,ast.Call)and isinstance(node.value.func,ast.Name)and node.value.func.id=='normalize':return None
        return self.generic_visit(node)
assert ast.dump(RemoveRepeatNormalizer().visit(ast.parse(earlier)),include_attributes=False)==ast.dump(ast.parse(current),include_attributes=False),'Presentation patch changed more than removing duplicate normalizer'
entry0=load('round29/entrypoints-final/results-0.json');entry1=load('round29/entrypoints/results-1.json');assert entry0['all_expected_only']and entry0['completed']==5 and entry1['all_expected_only']and entry1['completed']==6;validator=schema()
for row in entry0['rows']:
    validator.assertValid(etree.parse(row['candidate']));manifest=json.loads((Path(row['candidate']).parent.parent/'manifest.json').read_text())
    for r in manifest['code']:assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
for row in entry1['rows']:
    assert row['octaves_changed']==0 and row['byte_identical'];p=load(str(Path(row['candidate']).parent.relative_to(ROOT)/'source-closed-octave-plan.json'));assert not p['transactions'];validator.assertValid(etree.parse(row['candidate']))
candidate=ROOT/'round29/entrypoints-final/op62-on/page-06/source.candidate.musicxml';assert candidate.read_bytes()==(ROOT/'round29/op62-v1/candidate.musicxml').read_bytes()
ctrl=load('round29/production-controls/results.json');assert ctrl['all_passed']and ctrl['passed']==ctrl['total']==16
reg=load('round29/current-replay-verification.json');assert reg['final_transfer_replayed']==33 and reg['unchanged_pages']==32 and reg['all33_non_octave_fields_preserved']
evaluation=load('round29/production-op62-evaluation/evaluation.json');assert evaluation['strict_fields']==evaluation['native_timed']==[155,155]and evaluation['complete_timed_bars']==9
structure=load('round29/structure-verification.json');assert structure['only_octaves_and_two_source_direction_nodes_changed']and structure['all_original_engraving_expression_nodes_preserved']
layout=load('round29/written-octave-verification/results.json');assert layout['source_scope_written_and_sounding_octaves_agree']and [r['checked']for r in layout['rows']]==[155,488]
first=load('round28/unseen-op62/first-inference-frozen-result.json');assert hashlib.sha256(Path(first['candidate']).read_bytes()).hexdigest()==first['candidate_sha256']
new=load('round29/unseen-op55no2/first-inference-frozen-result.json');assert hashlib.sha256(Path(new['candidate']).read_bytes()).hexdigest()==new['candidate_sha256'];frozen=load('round29/unseen-op55no2/frozen-before-acquisition.json');assert len(frozen)==133
for r in frozen:assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']
ne=load('round29/unseen-op55no2/first-page-evaluation.json')['comparisons'][1];nn=load('round29/unseen-op55no2/native-first-results.json');assert ne['source_notes']==202 and ne['observed_notes']==201 and ne['strict_matches']==102 and nn['totals']['actual_playback']['candidate']['exact_matches']==102 and len(nn['rows'])==10 and not nn['full_page_pass'];intake=load('round29/unseen-op55no2/reference-intake.json');assert intake['acquired_utc']>new['completed_utc']and intake['after_first_inference_completed'];validator.assertValid(etree.parse(new['candidate']))
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt'];freeze=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(ROOT/'round29/production-frozen.json').write_text(json.dumps(freeze,indent=2))
result={'round':29,'date':'2026-11-12','candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'frozen_production_files':len(freeze),'new_option':'--source-closed-octaves','op62_post_reference_development':{'strict':[155,155],'native_timed':[155,155],'complete_timed_bars':[9,9],'changed_octave_notes':12,'first_frozen_failure_still':[143,155],'whole_expressions_or_engraving_certified':False},'source_fragment_and_atomic_state_controls':[16,16],'production_source_inference_regression_pages':33,'final_transfer_replay_pages':33,'unchanged_old_pages':32,'other_source_reviewed_corrections':{'case':'op53-page-14','octave_notes':5,'source_cropped_and_reviewed':True},'final_changed_branch_entrypoints':entry0,'unaffected_zero_transaction_entrypoints':entry1,'zero_transaction_entrypoints_safe_under_presentation_only_patch_proven_by_ast':True,'all_original_accidental_and_non_octave_event_fields_preserved':True,'original_octave_scope_layouts_preserved_or_conflicts_withheld':True,'written_and_sounding_octave_layout_audits':[{'case':r['case'],'checked':r['checked'],'passes':r['passes']}for r in layout['rows']],'old_op15_development_output_unchanged':True,'new_frozen_unseen_test':{'work':'Chopin Nocturne Op55No2','selected_pdf_page':5,'source_labels':[58,67],'whole_source_measures':10,'frozen_files':133,'frozen_candidate':new['candidate'],'frozen_candidate_sha256':new['candidate_sha256'],'all_code_unchanged_through_evaluation':True,'reference_only_after_seal':True,'expected_notes':202,'observed_notes':201,'strict_matches':102,'native_actual':nn['totals']['actual_playback']['candidate'],'whole_page_pass':False,'reference_range_corrected_from_initial9_to_complete10_bars':True,'incorrect_range_intermediate_saved':True},'general_goal_complete':False,'remaining':'Op55No2 measured tuplets/polyphony/inventory and source58 inherited octave; oldOp15 four ambiguous octaves/source tempo; full expressions/layout and further unseen validation'}
(ROOT/'round29/final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['final_changed_branch_entrypoints','unaffected_zero_transaction_entrypoints']},indent=2))
code=ROOT/'round29/code';code.mkdir(exist_ok=True)
for p in [ROOT/'run_free_cadenza.py']+sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py')):
    target=code/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
