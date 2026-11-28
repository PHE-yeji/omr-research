from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round22/evaluate_production.py').read_text(encoding='utf-8').replace('round22/runner-page04/page-04/source.candidate.musicxml','round25/roles-v1/candidate.musicxml').replace('round22/runner-page04','round25/roles-v1').replace('round22/native-production','round25/native-roles')
exec(compile(source,str(ROOT/'round22/evaluate_production.py'),'exec'))
