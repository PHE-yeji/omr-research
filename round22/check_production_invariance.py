from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round22/test_invariance.py').read_text(encoding='utf-8').replace("sys.path[:0]=[str(ROOT/'round22'),str(ROOT/'rhythm'),str(ROOT/'scripts')]","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from mixed_attack_clock import','from source_mixed_attack_clock import').replace('from chord_lobes import','from source_chord_lobes import').replace('from beam_identity_pitch import','from source_beam_identity_pitch import').replace("ROOT/'round22/invariance'","ROOT/'round22/production-invariance'")
exec(compile(source,str(ROOT/'round22/test_invariance.py'),'exec'))
