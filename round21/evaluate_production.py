"""Evaluate the actual full entry-point output, separately from combined prototypes."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round20/evaluate_first.py').read_text(encoding='utf-8').replace("candidate=OUT/'first-inference/page-04/source.candidate.musicxml'","candidate=ROOT/'round21/runner-page04-final/page-04/source.candidate.musicxml'").replace("OUT/'first-page-evaluation.json'","ROOT/'round21/runner-page04-final/page-evaluation.json'").replace("OUT/'reference-events.json'","ROOT/'round21/runner-page04-final/reference-events.json'").replace("'frozen_candidate'","'development_entrypoint_candidate'")
exec(compile(source,str(ROOT/'round20/evaluate_first.py'),'exec'))
p=ROOT/'round21/runner-page04-final/page-evaluation.json';r=json.loads(p.read_text());r.update(post_reference_development=True,frozen_inference_code_unchanged=False,first_inference_preserved_at='round20/first-page-evaluation.json');p.write_text(json.dumps(r,indent=2))
source=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').replace("ROOT/'round20/native-first'","ROOT/'round21/native-production'").replace("ROOT/'round20/first-inference/page-04/source.candidate.musicxml'","ROOT/'round21/runner-page04-final/page-04/source.candidate.musicxml'")
exec(compile(source,str(ROOT/'round20/verify_native_page.py'),'exec'))
