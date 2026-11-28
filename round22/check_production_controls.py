"""Run the exact image ablations through the owning production scheduler."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round22/test_clock_controls.py').read_text(encoding='utf-8').replace("sys.path[:0]=[str(ROOT/'round22'),str(ROOT/'rhythm'),str(ROOT/'scripts')]","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from mixed_attack_clock import plan','from source_mixed_attack_clock import plan').replace("ROOT/'round22/clock-controls'","ROOT/'round22/production-controls'")
exec(compile(source,str(ROOT/'round22/test_clock_controls.py'),'exec'))
