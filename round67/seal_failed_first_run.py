"""Seal the actual failed first run without reading its reference score."""
import hashlib
import json
import shutil
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67/unseen-op48no1';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();load=lambda p:json.loads(Path(p).read_text());target=O/'first-failed-run-seal.json';assert not target.exists();controller=load(O/'finish-controller.json');assert controller['stage']=='inference_terminal'and controller['inference_exit_code']==1
frozen=load(O/'frozen-before-acquisition.json');assert len(frozen)==273 and all(sha(q['path'])==q['sha256']for q in frozen);assert not list(O.glob('evaluation-only*'))
run=O/'first-inference';m=load(run/'manifest.json');baseline=load(run/'baseline/manifest.json');assert len(m['pages'])==4 and len(baseline['pages'])==6
files=[run/'manifest.json',run/'baseline/manifest.json',run/'frozen-inputs.json',O/'first-inference.log',run/'page-05/page-05/source-events.json',run/'page-05/page-05/augmented-segmentation.json',run/'page-05/page-05/beam-graph.json']
files += [Path(q['candidate'])for q in m['pages']]
for q in baseline['pages']:
 case=Path(q['directory']);files += [case/'source.musicxml',case/'source.png',case/'tokens.json',case/'segmentation.json']
snapshot=O/'failed-first-snapshot';snapshot.mkdir(exist_ok=False)
for p in [run/'manifest.json',run/'baseline/manifest.json',run/'frozen-inputs.json',O/'first-inference.log',run/'page-05/page-05/source-events.json']:
 dest=snapshot/p.relative_to(O);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
record={'first_complete_work_run_failed':True,'inference_exit_code':1,'completed_pages':4,'expected_pages':6,'all6_initial_model_predictions_preserved':True,'failure_reason':'Preserved chord root is missing; candidate requires review','failure_stage':'page5 initial source_cadenza export before all ordinary correction passes','files':[{'path':str(p.resolve()),'sha256':sha(p)}for p in dict.fromkeys(files)],'frozen_code_model_font_entries':273,'all273_inputs_unchanged':True,'reference_not_downloaded_or_read':True,'no_full_candidate_or_whole_work_success_claimed':True,'no_original_prediction_modified':True,'general_goal_complete':False};target.write_text(json.dumps(record,indent=2));print(json.dumps({k:v for k,v in record.items()if k!='files'},indent=2))
