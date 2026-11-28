from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round26/regress_clock.py').read_text(encoding='utf-8').replace("sys.path.insert(0,str(ROOT/'round26'))","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from polyphonic_source_clock import','from source_polyphonic_clock import').replace("ROOT/'round26/old-regression'","ROOT/'round26/production-old-regression'")
exec(compile(source,str(ROOT/'round26/regress_clock.py'),'exec'))
