"""Use five measured long ink lines when masking a local printed clef.

Subpixel segmentation drift can leave thin staff remnants connecting an entire
treble clef to neighbouring ink. The unchanged whole-glyph class competition
then rejects it as a fragment. Only the local line mask is refined here.
"""
import copy
import sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_small_clef_context import read as classify
from source_crosschecked_staff_ruler import measured_lines
from octave_lines import staff_lines

def read(gray,staff,point):
    x,y=point;ys=staff_lines(staff,x);unit=float(np.mean(np.diff(ys)))
    proof=measured_lines(gray,{'center':[x,float(np.mean(ys))]},staff,unit)
    if proof is None:
        result=classify(gray,staff,point)
        result['actual_line_mask_refinement']='not_established_original_reader_retained'
        return result
    local=copy.deepcopy(staff)
    for p in local['points']:
        p['source_lines']=[[old[0],proof['lines'][i]]for i,old in enumerate(p['source_lines'])]
    result=classify(gray,local,point)
    result.update(actual_line_mask_refinement='five_measured_long_strokes_in_two_independent_domains',
        actual_line_proof=proof,source_pixels_not_modified=True,
        original_class_thresholds_and_complete_glyph_checks_unchanged=True,
        local_mask_only_not_a_pagewide_geometry_replacement=True)
    return result
