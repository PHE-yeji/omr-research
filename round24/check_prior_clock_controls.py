from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for file in ['check_production_controls.py','check_production_invariance.py']:
    text=(ROOT/'round23'/file).read_text(encoding='utf-8')
    text=text.replace("ROOT/'round23/production-controls'","ROOT/'round24/prior-clock-controls'").replace("ROOT/'round23/production-invariance'","ROOT/'round24/prior-clock-invariance'")
    exec(compile(text,str(ROOT/'round23'/file),'exec'),{'__file__':str(ROOT/'round23'/file)})
