from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round24/test_pitch_controls.py').read_text(encoding='utf-8').replace("[str(ROOT/'round24'),str(ROOT/'rhythm'),str(ROOT/'scripts')]","[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from beam_identity_pitch import','from source_beam_identity_pitch import').replace("ROOT/'round24/pitch-controls'","ROOT/'round24/production-pitch-controls'")
exec(compile(source,str(ROOT/'round24/test_pitch_controls.py'),'exec'))
