"""Reuse the unchanged evaluator with round15 paths; retain round14 evidence."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round14/evaluate_op53.py').read_text().replace("ROOT/'round14/final-verified'","ROOT/'round15/prior-regression'").replace("ROOT/'round14/op53-new-entrypoint-evaluation.json'","ROOT/'round15/op53-evaluation.json'").replace("ROOT/'round14/op53-final-pages.json'","ROOT/'round15/op53-final-pages.json'")
exec(compile(source,str(ROOT/'round14/evaluate_op53.py'),'exec'))
