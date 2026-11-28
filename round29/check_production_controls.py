from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round29/test_transfer.py').read_text(encoding='utf-8').replace("sys.path.insert(0,str(ROOT/'round29'))","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from closed_octave_transfer import','from source_closed_octave_transfer import').replace('from beam_corner_evidence import','from source_beam_corner_evidence import').replace("ROOT/'round29/controls'","ROOT/'round29/production-controls'")
exec(compile(source,str(ROOT/'round29/test_transfer.py'),'exec'))
