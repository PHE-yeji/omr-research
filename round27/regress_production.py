from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round27/regress_clock.py').read_text(encoding='utf-8').replace("sys.path.insert(0,str(ROOT/'round27'))","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from anchor_source_clock import','from source_anchor_clock import').replace("ROOT/'round27/old-regression'","ROOT/'round27/production-old-regression'")
exec(compile(source,str(ROOT/'round27/regress_clock.py'),'exec'))
