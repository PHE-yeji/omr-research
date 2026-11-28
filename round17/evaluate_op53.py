from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round14/evaluate_op53.py').read_text().replace("ROOT/'round14/final-verified'","ROOT/'round17/prior-regression-final'").replace("ROOT/'round14/op53-new-entrypoint-evaluation.json'","ROOT/'round17/op53-evaluation.json'").replace("ROOT/'round14/op53-final-pages.json'","ROOT/'round17/op53-final-pages.json'")
exec(compile(source,str(ROOT/'round14/evaluate_op53.py'),'exec'))
