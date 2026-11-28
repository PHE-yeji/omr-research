from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round23/regress_old.py').read_text(encoding='utf-8').replace("[str(ROOT/'round23'),str(ROOT/'rhythm'),str(ROOT/'scripts')]","[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from mixed_attack_clock import','from source_mixed_attack_clock import').replace("ROOT/'round23/old-regression'","ROOT/'round23/production-old-regression'")
exec(compile(source,str(ROOT/'round23/regress_old.py'),'exec'))
