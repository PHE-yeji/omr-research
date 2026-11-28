from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round23/regress_production.py').read_text(encoding='utf-8').replace("ROOT/'round23/production-old-regression'","ROOT/'round26/prior-clock-regression'")
exec(compile(source,str(ROOT/'round23/regress_production.py'),'exec'))
