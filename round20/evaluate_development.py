"""Reuse exactly the frozen evaluator/importer with a new candidate path."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round20/evaluate_first.py').read_text(encoding='utf-8').replace("candidate=OUT/'first-inference/page-04/source.candidate.musicxml'","candidate=OUT/'development-pitch-v1/candidate.musicxml'").replace("OUT/'first-page-evaluation.json'","OUT/'development-pitch-v1/page-evaluation.json'").replace("OUT/'reference-events.json'","OUT/'development-pitch-v1/reference-events.json'")
exec(compile(source,str(ROOT/'round20/evaluate_first.py'),'exec'))
source=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').replace("ROOT/'round20/native-first'","ROOT/'round20/native-development'").replace("ROOT/'round20/first-inference/page-04/source.candidate.musicxml'","ROOT/'round20/development-pitch-v1/candidate.musicxml'")
exec(compile(source,str(ROOT/'round20/verify_native_page.py'),'exec'))
