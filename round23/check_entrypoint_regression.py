from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round22/check_entrypoint_regression.py').read_text(encoding='utf-8').replace("ROOT/'round22/entrypoint-regression'","ROOT/'round23/entrypoint-regression'")
exec(compile(source,str(ROOT/'round22/check_entrypoint_regression.py'),'exec'))
