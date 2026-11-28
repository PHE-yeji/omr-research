"""Evaluation only: the recognition module does not import this file."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round20/evaluate_first.py').read_text(encoding='utf-8').replace("candidate=OUT/'first-inference/page-04/source.candidate.musicxml'","candidate=ROOT/'round21/development-v1/candidate.musicxml'").replace("OUT/'first-page-evaluation.json'","ROOT/'round21/development-v1/page-evaluation.json'").replace("OUT/'reference-events.json'","ROOT/'round21/development-v1/reference-events.json'")
exec(compile(source,str(ROOT/'round20/evaluate_first.py'),'exec'))
source=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').replace("ROOT/'round20/native-first'","ROOT/'round21/native-development'").replace("ROOT/'round20/first-inference/page-04/source.candidate.musicxml'","ROOT/'round21/development-v1/candidate.musicxml'")
exec(compile(source,str(ROOT/'round20/verify_native_page.py'),'exec'))
