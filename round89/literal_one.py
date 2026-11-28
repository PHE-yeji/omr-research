"""Physical-text support at discrete pixel height boundaries."""
import copy
import math
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / p) for p in ['round77', 'round76', 'round75', 'round72']]
from source_glyph_groups import glyph_groups
from source_positions import refine_row
from source_lyric_corroboration import source_observation

_server = None


def isolated_server():
    global _server
    if _server is None:
        from rapidocr import RapidOCR
        from rapidocr.utils.typings import OCRVersion, ModelType
        _server = RapidOCR(params={'EngineConfig.onnxruntime.intra_op_num_threads': 2,
                                  'EngineConfig.onnxruntime.inter_op_num_threads': 2,
                                  'Global.log_level': 'warning', 'Global.text_score': 0,
                                  'Rec.ocr_version': OCRVersion.PPOCRV5,
                                  'Rec.model_type': ModelType.SERVER})
    return _server


def annotate(row, other, gray, isolated_engine=None):
    result = copy.deepcopy(row)
    groups = glyph_groups(gray, row)
    other = refine_row(other, gray)
    tokens = [c for s in result['segments'] for c in s['characters']]
    for char in tokens:
        if char['text'] != '一' or char['confidence'] < .9 or char.get('source_horizontal_text_support'):
            continue
        proof = char.get('source_glyph_proof')
        if not proof:
            continue
        matches = [i for i, g in enumerate(groups)
                   if all(g[k] == proof[k] for k in ['box', 'ink_pixels', 'height', 'width'])]
        if len(matches) != 1:
            continue
        index = matches[0]
        glyph = groups[index]
        references = [c['source_glyph_proof'] for c in tokens
                      if c.get('source_glyph_proof') and c['text'] != '一' and c['confidence'] >= .85
                      and c['source_glyph_proof']['height'] / c['source_glyph_proof']['width'] >= .5
                      and any(all(g[k] == c['source_glyph_proof'][k]
                                  for k in ['box', 'ink_pixels', 'height', 'width']) for g in groups)]
        references = sorted(references, key=lambda p: abs(p['x'] - glyph['x']))[:4]
        if len(references) < 2:
            continue
        font_height = float(np.median([g['height'] for g in references]))
        font_top = float(np.median([g['box'][1] for g in references]))
        if max(g['height'] for g in references) - min(g['height'] for g in references) > .25 * font_height:
            continue
        width_em = glyph['width'] / font_height
        center = ((glyph['box'][1] + glyph['box'][3]) / 2 - font_top) / font_height
        continuous, discrete = .2 * font_height, math.ceil(.2 * font_height)
        # A raster extent is an integer count of covered pixel rows. This
        # extra path addresses only the fractional-to-integer boundary and
        # requires an additional isolated reading; the old rule stays intact.
        if not (continuous < glyph['height'] <= discrete and .6 <= width_em <= 1.15 and .25 <= center <= .65):
            continue
        vote = source_observation(row, groups, index, [other])
        if not vote or vote['text'] != '一' or vote['score'] < .9:
            continue
        x0, y0, x1, y1 = glyph['box']
        margin = round(.4 * font_height)
        view = cv2.copyMakeBorder(gray[y0:y1, x0:x1], margin, margin, margin, margin,
                                  cv2.BORDER_CONSTANT, value=255)
        engine = isolated_engine or isolated_server()
        answer = engine(view, use_det=False, use_cls=False, use_rec=True)
        texts, scores = list(answer.txts or []), list(map(float, answer.scores))
        if texts != ['一'] or not scores or scores[0] < .9:
            continue
        char['source_horizontal_text_support'] = {
            'method': 'integer_raster_coverage_boundary_plus_isolated_server_and_original_views',
            'continuous_height_limit': continuous, 'integer_pixel_height_limit': discrete,
            'observed_height_pixels': glyph['height'], 'requires_two_original_ocr_views': True,
            'other_decoder_vote': vote, 'isolated_server_texts': texts, 'isolated_server_scores': scores,
            'font_source_boxes': [g['box'] for g in references], 'font_height': font_height,
            'stroke_width_em': width_em, 'stroke_center_fraction': center,
            'source_pixels_not_modified': True, 'scores_are_correlated_not_calibrated_probabilities': True}
    return result
