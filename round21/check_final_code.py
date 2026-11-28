"""Final-code rerun after adding the rest-role refusal guard."""
import hashlib,json,runpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_measured_backbone import plan,apply
OUT=ROOT/'round21/final-code-check';OUT.mkdir(exist_ok=True)
c=ROOT/'round20/first-inference/baseline/page-04';cache=ROOT/'round20/first-inference/page-04';seg=json.loads((cache/'augmented-segmentation.json').read_text());beams=json.loads((cache/'beam-graph.json').read_text());spans=json.loads((cache/'source-events.json').read_text())['octave_spans'];model=ROOT/'accidental-cnn/experiment3/model.pt'
p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',seg,beams,spans,model);(OUT/'plan.json').write_text(json.dumps(p,indent=2));apply(p,cache/'source.candidate.musicxml',OUT/'candidate.musicxml')
assert (OUT/'candidate.musicxml').read_bytes()==(ROOT/'round21/runner-page04-final/page-04/source.candidate.musicxml').read_bytes()
# Re-execute prior full-entry source inputs through the final module too.
rows=[]
for row in json.loads((ROOT/'round21/entrypoint-regression/results.json').read_text())['rows']:
    candidate=Path(row['candidate']);folder=candidate.parent;manifest=json.loads((folder.parent/'manifest.json').read_text());case=Path(manifest['pages'][0]['case']);s=json.loads((folder/'augmented-segmentation.json').read_text());b=json.loads((folder/'beam-graph.json').read_text());sp=json.loads((folder/'source-events.json').read_text())['octave_spans'];q=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',s,b,sp,model);assert not q['proposals'];rows.append({'case':row['case'],'final_module_no_proposals':True,'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest()})
runpy.run_path(str(ROOT/'round21/check_rest_guard.py'))
(OUT/'results.json').write_text(json.dumps({'same_actual_candidate_bytes':True,'prior_entry_inputs':rows,'rest_guard_pass':True},indent=2));print('final production code checked; candidate unchanged; prior entrypoints unchanged')
