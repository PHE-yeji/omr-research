from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round28/test_arpeggio.py').read_text(encoding='utf-8').replace("[str(ROOT/'round28'),str(ROOT/'rhythm'),str(ROOT/'scripts')]","[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace("ROOT/'round28/controls'","ROOT/'round28/production-controls'")
exec(compile(source,str(ROOT/'round28/test_arpeggio.py'),'exec'))
