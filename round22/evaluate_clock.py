"""Compare the entire saved experimental page; reference is evaluation only."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round20/evaluate_first.py').read_text(encoding='utf-8').replace("candidate=OUT/'first-inference/page-04/source.candidate.musicxml'","candidate=ROOT/'round22/clock-v1/candidate.musicxml'").replace("OUT/'first-page-evaluation.json'","ROOT/'round22/clock-v1/page-evaluation.json'").replace("OUT/'reference-events.json'","ROOT/'round22/clock-v1/reference-events.json'").replace("'frozen_candidate'","'post_reference_development_candidate'")
exec(compile(source,str(ROOT/'round20/evaluate_first.py'),'exec'))
p=ROOT/'round22/clock-v1/page-evaluation.json';r=json.loads(p.read_text());r.update(post_reference_development=True,frozen_inference_code_unchanged=False);p.write_text(json.dumps(r,indent=2))
source=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').replace("ROOT/'round20/native-first'","ROOT/'round22/native-clock'").replace("ROOT/'round20/first-inference/page-04/source.candidate.musicxml'","ROOT/'round22/clock-v1/candidate.musicxml'")
exec(compile(source,str(ROOT/'round20/verify_native_page.py'),'exec'))
