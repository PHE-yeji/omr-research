from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round29/evaluate_transfer.py').read_text(encoding='utf-8').replace("ROOT/'round29/op62-v1'","ROOT/'round29/production-op62-evaluation'").replace("candidate=OUT/'candidate.musicxml'","candidate=ROOT/'round29/entrypoints-final/op62-on/page-06/source.candidate.musicxml'")
out=ROOT/'round29/production-op62-evaluation';out.mkdir(exist_ok=True)
exec(compile(source,str(ROOT/'round29/evaluate_transfer.py'),'exec'))
