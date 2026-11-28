from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round24/test_empty_slot.py').read_text(encoding='utf-8').replace("[str(ROOT/'round24'),str(ROOT/'rhythm'),str(ROOT/'scripts')]","[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from beam_identity_pitch import','from source_beam_identity_pitch import').replace("ROOT/'round24/empty-slot-controls'","ROOT/'round24/production-empty-slot-controls'")
exec(compile(source,str(ROOT/'round24/test_empty_slot.py'),'exec'))
