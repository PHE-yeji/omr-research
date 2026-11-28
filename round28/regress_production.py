from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round27/regress_arpeggio_prototype.py').read_text(encoding='utf-8').replace("sys.path.insert(0,str(ROOT/'round27'))","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from arpeggio_notation_prototype import','from source_arpeggio import').replace("ROOT/'round27/arpeggio-old-regression'","ROOT/'round28/production-old-regression'")
exec(compile(source,str(ROOT/'round27/regress_arpeggio_prototype.py'),'exec'))
