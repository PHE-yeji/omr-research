"""Retest previous source mechanisms, without overwriting historical evidence."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round14/source_controls.py').read_text().replace("ROOT/'round14/source-controls'","ROOT/'round15/prior-source-controls'")
exec(compile(source,str(ROOT/'round14/source_controls.py'),'exec'))
