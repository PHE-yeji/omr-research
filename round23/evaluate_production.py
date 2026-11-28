from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round22/evaluate_production.py').read_text(encoding='utf-8').replace("round22/runner-page04","round23/runner-page04").replace("round22/native-production","round23/native-production")
exec(compile(source,str(ROOT/'round22/evaluate_production.py'),'exec'))
