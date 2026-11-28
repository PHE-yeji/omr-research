from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round27/common_tempo_evaluation.py').read_text(encoding='utf-8').replace("ROOT/'round27/common-tempo-evaluation'","ROOT/'round28/common-tempo-evaluation'").replace("ROOT/'round27/clock-v1/candidate.musicxml'","ROOT/'round28/entrypoints/new-page-on/page-04/source.candidate.musicxml'")
exec(compile(source,str(ROOT/'round27/common_tempo_evaluation.py'),'exec'))
