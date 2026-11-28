"""Unique actual printed sign: generic glyph, scan CNN and detector agree."""
import functools
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'accidental-cnn')]
from accidental_shapes import candidates
from glyph_reader import GlyphReader,ALTERS

@functools.lru_cache(maxsize=1)
def reader():return GlyphReader(ROOT/'accidental-cnn/experiment3/model.pt')

def read(gray,head,unit,left,marks):
    if len(marks)!=1 or not marks[0]['cls'].startswith('accid_'):return None
    choices=[c for c in candidates(gray,head['center'],unit,left)if c['classification']['distance']<.6 and c['classification']['margin']>.6 and .2<c['head_gap_units']<2.5]
    if len(choices)!=1:return None
    glyph=choices[0];kind=glyph['classification']['kind'];mark=marks[0]
    if mark['cls']!='accid_'+kind:return None
    a=glyph['box'];b=mark['box'];intersection=max(0,min(a[0]+a[2],b[2])-max(a[0],b[0]))*max(0,min(a[1]+a[3],b[3])-max(a[1],b[1]))
    if intersection/max(1,a[2]*a[3])<.65:return None
    cnn=reader().read(gray,[head],unit,{0:left})[0]
    if cnn['kind']!=kind or cnn['alter']!=ALTERS[kind]:return None
    return {'kind':kind,'alter':ALTERS[kind],'glyph':glyph,'scan_classifier':cnn,'owning_detector_mark':mark,
        'source_pixels_required':True,'reference_used':False,'model_score_is_not_accuracy':True}
