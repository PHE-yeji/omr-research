"""Final implementation actual entrypoints; earlier failure artifacts kept."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];source=(ROOT/'round29/check_entrypoints.py').read_text(encoding='utf-8').replace("ROOT/'round29/entrypoints'","ROOT/'round29/entrypoints-final'");exec(compile(source,str(ROOT/'round29/check_entrypoints.py'),'exec'))
