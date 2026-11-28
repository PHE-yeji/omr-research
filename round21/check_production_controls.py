"""Run the same actual ink controls through the owning production module."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round21/test_source_controls.py').read_text(encoding='utf-8').replace("sys.path.insert(0,str(ROOT/'round21'))","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]")
source=source.replace('from measured_backbone import plan,apply','from source_measured_backbone import plan,apply').replace("ROOT/'round21/source-controls'","ROOT/'round21/production-controls'")
exec(compile(source,str(ROOT/'round21/test_source_controls.py'),'exec'))
