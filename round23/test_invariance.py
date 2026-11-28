from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round22/test_invariance.py').read_text(encoding='utf-8').replace("[str(ROOT/'round22'),str(ROOT/'rhythm'),str(ROOT/'scripts')]","[str(ROOT/'round23'),str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from chord_lobes import','from source_chord_lobes import').replace('from beam_identity_pitch import','from source_beam_identity_pitch import').replace("ROOT/'round22/invariance'","ROOT/'round23/invariance'").replace("assert len(base['proposals'])==1","assert len(base['proposals'])==2").replace("ROOT/'round22/clock-v1/candidate.musicxml'","ROOT/'round23/clock-v1/candidate.musicxml'")
exec(compile(source,str(ROOT/'round22/test_invariance.py'),'exec'))
