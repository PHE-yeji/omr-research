"""Verify first-test preservation and the developed complete-PDF candidate."""
import datetime
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze

load = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
case = ROOT/'round71/unseen-prelude-op28-4'
old = ROOT/'round70/stack-final-frozen-v3.json'
frozen_path = ROOT/'round71/prelude-owner-v1/frozen-inputs.json'
frozen = load(frozen_path)
assert len(frozen)==292 and all(sha(r['path'])==r['sha256'] for r in frozen)
assert {(r['path'],r['sha256']) for r in load(old)} <= {(r['path'],r['sha256']) for r in frozen}
seal = load(case/'first-run-seal.json')
assert all(sha(r['path'])==r['sha256'] for r in seal['files'])
assert seal['sealed_local'] < load(case/'reference-acquisition.json')['downloaded_local']
manifest = load(ROOT/'round71/prelude-owner-v1/manifest.json')
candidate = Path(manifest['candidate'])
assert manifest['source_accidental_owner_veto_enabled'] and sha(candidate)==manifest['candidate_sha256']
evaluation = load(ROOT/'round71/prelude-owner-evaluation-v1.json')
assert sha(candidate)==evaluation['candidate_sha256']
previous = case/'first-whole-pdf/candidate.musicxml'
before, after = analyze(previous)[1], analyze(candidate)[1]
assert len(before)==len(after)
differences = []
for i, (a,b) in enumerate(zip(before, after)):
    keys = {k for k in a if a[k]!=b[k]}
    assert keys <= {'alter','accidental'}, (i, keys)
    if keys:
        differences.append({'ordinal_with_rests':i,'before':a,'after':b})
pitched_changes = [d for d in differences if d['before']['alter']!=d['after']['alter']]
assert len(pitched_changes)==1
change = pitched_changes[0]
assert (change['before']['step'],change['before']['octave'],change['before']['alter'],change['after']['alter'])==('F','3','1','0')
controls = load(ROOT/'round71/owner-controls-v1/results.json')
assert controls['all_passed'] and len(controls['tests'])==3
red = load(ROOT/'round71/owner-red-v1/results.json')
assert not red['all_passed']
scan = load(ROOT/'round71/prior-owner-scan-v1/results.json')
assert len(scan['pages'])==14 and all(r['exact_legacy_change_list_preserved'] and r['all_input_bytes_unchanged'] for r in scan['pages'])
assert sum(r['original_changes'] for r in scan['pages'])==5
target = ROOT/'round71/stack-final-frozen-v1.json'
assert not target.exists()
target.write_bytes(frozen_path.read_bytes())
record = {
    'verified_local':datetime.datetime.now().isoformat(), 'frozen_inputs':292,
    'all292_inputs_unchanged':True, 'previous289_inputs_preserved':True,
    'first_prediction_and_first_full_result_unchanged':True,
    'first_seal_precedes_reference_acquisition':True,
    'candidate':str(candidate), 'candidate_sha256':sha(candidate),
    'strict':evaluation['strict'],
    'actual_midi':{k:evaluation['actual_midi'][k] for k in ['status','expected','observed','matches','full_equal']},
    'only_one_pitched_alter_changed_vs_first_result':True,
    'all_note_rest_voice_clock_and_grace_fields_preserved':True,
    'explicit_accidental_labels_also_normalized':True,
    'controls_passed':3, 'prior_source_plan_pages':14,
    'all5_prior_accidental_edits_retained':True, 'prior_scan_not_full_accuracy_regression':True,
    'development_after_reference_consumed':True, 'new_model_inference_not_run_for_development':True,
    'owner_guard_is_positive_contradiction_veto_not_universal_certification':True,
    'remaining':'Eight model G3 sharps instead of naturals in printed measure13; original Op48 failures persist',
    'general_goal_complete':False,
}
(ROOT/'round71/development-verification.json').write_text(json.dumps(record, indent=2))
handoff = {**record, 'latest_entrypoint':str(ROOT/'round71/run_source_supported.py'),
           'frozen_input_manifest':str(target), 'first_test_evaluation':str(case/'first-final-evaluation.json'),
           'current_report':str(ROOT/'report-round71.html'),
           'pending':['Do not call this a new blind success: first frozen593/602 failure retained',
                      'Prove ordinary empty accidental slots and source key context without erasing genuine signs',
                      'Resolve original Op48 source completeness and clock errors; arpeggio importer anomaly remains separate'],
           'one_shot_scripts_not_to_rerun':['acquire_holdout.py','run_first_test.py','verify_checkpoint.py']}
(ROOT/'round71/HANDOFF.json').write_text(json.dumps(handoff, indent=2))
print(json.dumps(record, indent=2))
