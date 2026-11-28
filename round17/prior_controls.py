"""Retest prior image mechanisms under current source, preserve old evidence."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name,old,new in [('round14/source_controls.py','round14/source-controls','round17/prior-long-source-controls'),('round15/source_controls.py','round15/source-controls','round17/prior-op45-source-controls')]:
    source=(ROOT/name).read_text().replace("ROOT/'"+old+"'","ROOT/'"+new+"'")
    exec(compile(source,str(ROOT/name),'exec'),{'__file__':str(ROOT/name),'__name__':'__main__'})
