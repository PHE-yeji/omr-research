"""Seal all first predictions before reference acquisition."""
import datetime,hashlib,json,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round61/new-work-satie';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert not (O/'first-seal.json').exists()and not(O/'evaluation-only-publisher.mxl').exists()and not(O/'evaluation-only-publisher.musicxml').exists()
freeze=json.loads((O/'frozen-before-acquisition.json').read_text());assert len(freeze)==252 and all(sha(q['path'])==q['sha256']for q in freeze)
m=json.loads((O/'first-inference/manifest.json').read_text());assert m['complete_pdf_pages']==len(m['pages'])==2 and not m['cached_baseline']and m['prefix_reinferred']and all(not q['upstream_stage_reused_with_hash_checks']for q in m['pages'])
assert freeze==json.loads((O/'first-inference/frozen-inputs.json').read_text())
candidate=Path(m['candidate']);assert sha(candidate)==m['candidate_sha256'];sealed=O/'sealed-first-assembled.musicxml';assert not sealed.exists();shutil.copy2(candidate,sealed)
record={'sealed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'stack_entries':252,'all_stack_hashes_unchanged':True,'all_original_pdf_pages_inferred':2,'reference_acquired_before_seal':False,'no_tuning_after_work_selection':True,'known_training_data_overlap_not_established':True,'pages':[{'candidate':q['candidate'],'sha256':sha(q['candidate'])}for q in m['pages']],'candidate':str(sealed),'candidate_sha256':sha(sealed),'original_run_candidate':str(candidate),'original_run_candidate_sha256':sha(candidate),'no_cached_baseline_or_stage_reuse':True}
(O/'first-seal.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
