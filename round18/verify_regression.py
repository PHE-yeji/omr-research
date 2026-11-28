from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round17/verify_regression.py').read_text().replace("OUT=ROOT/'round17'","OUT=ROOT/'round18'").replace("ROOT/'round15/prior-regression'","ROOT/'round17/prior-regression-final'")
exec(compile(source,str(ROOT/'round17/verify_regression.py'),'exec'))
