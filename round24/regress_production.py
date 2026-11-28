from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round24/regress_pitch.py').read_text(encoding='utf-8').replace("[str(ROOT/'round24'),str(ROOT/'rhythm'),str(ROOT/'scripts')]","[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from beam_identity_pitch import','from source_beam_identity_pitch import').replace("ROOT/'round24/old-regression-final'","ROOT/'round24/production-old-regression'")
exec(compile(source,str(ROOT/'round24/regress_pitch.py'),'exec'))
