from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round23/check_production_controls.py').read_text(encoding='utf-8').replace("ROOT/'round23/production-controls'","ROOT/'round26/prior-clock-controls'")
exec(compile(source,str(ROOT/'round23/check_production_controls.py'),'exec'),{'__file__':str(ROOT/'round23/check_production_controls.py')})
source=(ROOT/'round24/check_prior_clock_invariance.py').read_text(encoding='utf-8').replace("ROOT/'round24/prior-clock-invariance-final'","ROOT/'round26/prior-clock-invariance'")
exec(compile(source,str(ROOT/'round24/check_prior_clock_invariance.py'),'exec'),{'__file__':str(ROOT/'round24/check_prior_clock_invariance.py')})
