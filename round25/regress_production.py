from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round25/regress_roles.py').read_text(encoding='utf-8').replace("sys.path.insert(0,str(ROOT/'round25'))","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from independent_stem_roles import','from source_independent_stem_roles import').replace("ROOT/'round25/old-regression'","ROOT/'round25/production-old-regression'")
exec(compile(source,str(ROOT/'round25/regress_roles.py'),'exec'))
