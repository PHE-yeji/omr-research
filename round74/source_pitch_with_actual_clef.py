"""Reuse the frozen source-position/export transactions with a better line mask.

The owning source reader binding is restored in finally. Calls in this isolated
experimental adapter are serial; no owning source file is edited.
"""
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round73'))
import source_pitch_outliers as owning
from source_pitch_outliers_v2 import correct as retained_export
from source_actual_line_clef import read

def propose(*args,**kwargs):
    saved=owning.read_clef
    try:
        owning.read_clef=read
        return owning.propose(*args,**kwargs)
    finally:owning.read_clef=saved

def correct(*args,**kwargs):
    saved=owning.read_clef
    try:
        owning.read_clef=read
        return retained_export(*args,**kwargs)
    finally:owning.read_clef=saved
