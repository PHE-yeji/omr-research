"""Actual source ablations for the newly recovered second mixed-value bar."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round22/test_clock_controls.py').read_text(encoding='utf-8').replace("[str(ROOT/'round22'),str(ROOT/'rhythm'),str(ROOT/'scripts')]","[str(ROOT/'round23'),str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace("ROOT/'round22/clock-controls'","ROOT/'round23/clock-controls'").replace("ROOT/'round22/clock-v1/plan.json'","ROOT/'round23/clock-v1/plan.json'").replace("p=base['proposals'][0]","p=base['proposals'][-1]")
exec(compile(source,str(ROOT/'round22/test_clock_controls.py'),'exec'))
