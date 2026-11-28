"""Run all 33 source pages through the actual integrated module."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round21/regress_old.py').read_text(encoding='utf-8').replace("sys.path.insert(0,str(ROOT/'round21'))","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]")
source=source.replace('from measured_backbone import plan,apply','from source_measured_backbone import plan,apply').replace("ROOT/'round21/old-page-regression'","ROOT/'round21/production-old-page-regression'").replace("'production_integrated':False","'production_integrated':True")
exec(compile(source,str(ROOT/'round21/regress_old.py'),'exec'))
