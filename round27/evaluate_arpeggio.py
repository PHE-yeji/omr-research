from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round22/evaluate_production.py').read_text(encoding='utf-8').replace('round22/runner-page04/page-04/source.candidate.musicxml','round27/arpeggio-prototype/candidate.musicxml').replace('round22/runner-page04','round27/arpeggio-prototype').replace('round22/native-production','round27/native-arpeggio-prototype')
exec(compile(source,str(ROOT/'round22/evaluate_production.py'),'exec'))
