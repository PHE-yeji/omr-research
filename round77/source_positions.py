"""Reuse source coordinate binding with paired-parenthesis-safe ink grouping."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round75'))
import source_spacing_positions_v2 as owning
from source_glyph_groups import glyph_groups

def refine_row(row,gray):
    original=owning.glyph_groups;owning.glyph_groups=glyph_groups
    try:return owning.refine_row(row,gray)
    finally:owning.glyph_groups=original
