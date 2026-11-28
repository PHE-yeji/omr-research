"""Assess full source-ornament entry without equating pitches to rhythm proof."""
import collections,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round19';sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads((ROOT/p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=load('round19/op27-full-entry/manifest.json');assert len(manifest['pages'])==6 and manifest.get('source_meter_audit')
assert all(sha(r['path'])==r['sha256']for r in manifest['code'])
for file in ['round19/production-frozen.json','round19/translation-control/frozen.json']:
    assert all(sha(r['path'])==r['sha256']for r in load(file))
valid=schema();rows=[];count=lambda ee:collections.Counter(json.dumps(e,sort_keys=True)for e in ee)
for i,row in enumerate(manifest['pages'],1):
    path=Path(row['candidate']);old=ROOT/'round18/op27-full-entry/source-document-meter'/f'page-{i:02}.musicxml';valid.assertValid(etree.parse(str(path)))
    before=analyze(old)[1];after=analyze(path)[1];changed=sorted(m for m in {e['measure_index']for e in before+after}if count([e for e in before if e['measure_index']==m])!=count([e for e in after if e['measure_index']==m]))
    rows.append({'page':i,'candidate':str(path),'byte_identical_to_round18':path.read_bytes()==old.read_bytes(),'music_changed_measures':changed,
                 'editorial_ornament_measures':row['editorial_ornament_measures'],'mask_added_heads':row['mask_head_cores_recovered'],'mask_invalid_removed':row['malformed_heads_removed'],'xsd_valid':True})
reg=[]
for name,current,prior in [('op53-page04','round19/op53-page04-feature/page-04/source.candidate.musicxml','round18/prior-regression-final/op53-page-04/candidate.musicxml'),('op53-page07','round19/op53-page07-feature/page-07/source.candidate.musicxml','round18/prior-regression-final/op53-page-07/candidate.musicxml'),('op45','round19/op45-feature-regression/page-04/source.candidate.musicxml','round18/op45-regression/page-04/source.candidate.musicxml')]:
    same=(ROOT/current).read_bytes()==(ROOT/prior).read_bytes();assert same;reg.append({'case':name,'feature_enabled':True,'actual_entry_byte_identical':same,'sha256':sha(ROOT/current)})
inventory=load('round19/op27-full-entry/evaluation34.json');native=load('round19/native-final/results.json');assert inventory['source_pitch_inventory_pass']and inventory['small_source_sequence_pass']and native['native_pitch_inventory_pass']and native['native_small_group_order_pitch_pass']
assert sha(manifest['pages'][4]['candidate'])==inventory['sha256']==native['candidate_sha256']
assert (OUT/'op27-full-entry/page-05/source.candidate.musicxml').read_bytes()==(OUT/'runner-page05/page-05/source.candidate.musicxml').read_bytes()
controls={}
for name in ['mask-core-controls-production','ornament-controls-production']:
    r=load('round19/'+name+'/results.json');assert r['all_pass'];controls[name]=len(r['results'])
assert load('round19/translation-control/results.json')['all_pass']
prior=load('round18/final-code-manifest.json');changed_existing=[Path(p['path']).relative_to(ROOT).as_posix()for p in prior if sha(p['path'])!=p['sha256']];assert changed_existing==['run_free_cadenza.py']
result={'date':'2026-11-12','full_pdf_actual_pages':6,'pages':rows,'actual_enabled_feature_regressions':reg,'source_pitch_inventory':34,'native_pitch_inventory':34,'ordinary_companion_pitch_written_time_pass':inventory['ordinary_companion_pitch_written_time_pass'],
 'editorial_grace_encoding_not_source_grace_classification':True,'fixed_small_note_ratio_claimed':False,'small_note_global_timing_certified':False,'ties_and_expression_certified':False,
 'opening_chord_independent_inference_geometry_certified':False,'source_pixel_controls':controls,'complete_translation_invariance':True,'prior_owning_module_changes':changed_existing,
 'previous33page_regression_is_retained_default_mode_evidence_not_feature_enabled33page_test':True,'general_goal_complete':False}
(OUT/'final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
