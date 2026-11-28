from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round23/evaluate_production.py').read_text(encoding='utf-8')
# Resolve the wrapper once, then substitute the actual candidate and paths.
source=(ROOT/'round22/evaluate_production.py').read_text(encoding='utf-8').replace('round22/runner-page04/page-04/source.candidate.musicxml','round24/pitch-v1/candidate.musicxml').replace('round22/runner-page04','round24/pitch-v1').replace('round22/native-production','round24/native-pitch')
exec(compile(source,str(ROOT/'round22/evaluate_production.py'),'exec'))
