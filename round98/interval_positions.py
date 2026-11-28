"""Recover unique original glyphs inside off-center CTC intervals."""
import copy
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round77'))
from source_positions import refine_row as old_refine
from source_glyph_groups import glyph_groups

def flat(row):
    return [c for s in row['segments'] for c in s['characters']]

def cjk(text):
    return len(text) == 1 and '\u4e00' <= text <= '\u9fff'

def bounds(char):
    points = np.asarray(char['box'])
    return float(points[:, 0].min()), float(points[:, 0].max())

def polygon(box):
    a,b,c,d = box
    return [[a,b],[c,b],[c,d],[a,d]]

def overlap(a, b):
    area = max(0,min(a[2],b[2])-max(a[0],b[0])) * max(0,min(a[3],b[3])-max(a[1],b[1]))
    denominator = min((a[2]-a[0])*(a[3]-a[1]), (b[2]-b[0])*(b[3]-b[1]))
    return area / denominator if denominator else 0

def refine_row(row, gray):
    result = old_refine(row, gray)
    h = row['bottom'] - row['top']
    groups = [g for g in glyph_groups(gray, row)
              if .65*h <= g['height'] <= 1.15*h and .5*h <= g['width'] <= 1.6*h]
    complete = dict(row, top=row['box'][1], bottom=row['box'][3])
    full = glyph_groups(gray, complete)
    claims, possibilities = {}, {}
    for si, segment in enumerate(row['segments']):
        for ci, char in enumerate(segment['characters']):
            if not cjk(char['text']):
                continue
            lo, hi = bounds(char)
            matches = [g for g in groups if max(0, min(hi,g['box'][2])-max(lo,g['box'][0])) >= .9*g['width']]
            if len(matches) != 1:
                continue
            group = matches[0]
            key = tuple(group['box'])
            claims[key] = claims.get(key, 0) + 1
            possibilities[si,ci] = group
    occupied = [c['source_glyph_proof']['box'] for c in flat(result) if c.get('source_glyph_proof')]
    recovered = set()
    for (si,ci), group in possibilities.items():
        if claims[tuple(group['box'])] != 1 or any(overlap(group['box'],box) >= .5 for box in occupied):
            continue
        # Preserve all pre-existing center-bound characters verbatim.
        if any(c.get('recognition_sequence_index') == ci for c in result['segments'][si]['characters']):
            continue
        original = row['segments'][si]['characters'][ci]
        enclosing = [g for g in full if overlap(g['box'],group['box']) >= .99
                     and abs(g['x']-group['x']) <= .1*h and g['height'] >= .65*h]
        if len(enclosing) != 1:
            continue
        char = copy.deepcopy(original)
        char.update(recognition_sequence_index=ci, ctc_estimate_before_ink_binding=copy.deepcopy(original['box']),
                    box=polygon(group['box']), source_glyph_proof=copy.deepcopy(group),
                    source_position_basis='unique_original_glyph_contained_in_original_ctc_interval',
                    source_interval_position_proof={'ctc_box':copy.deepcopy(original['box']),
                        'minimum_glyph_width_coverage':.9,'one_recognized_owner':True,
                        'full_original_crop_glyph':enclosing[0],'source_pixels_not_modified':True})
        result['segments'][si]['characters'].append(char)
        recovered.add((ci,original['text']))
    for segment in result['segments']:
        segment['characters'].sort(key=lambda c:c['recognition_sequence_index'])
    result['spacing_unanchored_characters'] = [c for c in result['spacing_unanchored_characters']
        if (c['recognition_sequence_index'],c['text']) not in recovered]
    return result

def propose(row, gray):
    result = copy.deepcopy(row)
    audit = {'additions':[], 'raw_inputs':[]}
    if not row.get('mobile_view') or not row.get('server_view'):
        return result, audit
    views = []
    for label in ['mobile_view','server_view']:
        path = Path(row[label]['view']).with_name('row.json')
        raw = json.loads(path.read_text(encoding='utf-8'))
        assert raw['spacing_view']['source_sha256'] == row['spacing_view']['source_sha256']
        assert raw['staff_index'] == row['staff_index']
        view = refine_row(raw, gray)
        viewmap = {}
        for char in flat(view):
            if char.get('source_glyph_proof'):
                viewmap.setdefault(tuple(char['source_glyph_proof']['box']), []).append(char)
        views.append(viewmap)
        audit['raw_inputs'].append({'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    old = [c['source_glyph_proof']['box'] for c in flat(row) if c.get('source_glyph_proof')]
    current = {tuple(g['box']) for g in glyph_groups(gray,row)}
    for box, first in views[0].items():
        if box not in current:
            continue
        second = views[1].get(box, [])
        if len(first) != 1 or len(second) != 1:
            continue
        pair = [first[0],second[0]]
        if not any(c.get('source_interval_position_proof') for c in pair) or any(overlap(box,b) >= .5 for b in old):
            continue
        if pair[0]['text'] != pair[1]['text'] or min(c['confidence'] for c in pair) < .4 or max(c['confidence'] for c in pair) < .9:
            continue
        char = copy.deepcopy(max(pair,key=lambda c:c['confidence']))
        char['source_interval_position_proof'] = copy.deepcopy(next(c['source_interval_position_proof'] for c in pair if c.get('source_interval_position_proof')))
        char['source_interval_position_proof']['pair'] = [dict(text=c['text'],confidence=c['confidence'],box=c['box']) for c in pair]
        char['source_interval_position_proof']['raw_inputs'] = audit['raw_inputs']
        center = sum(bounds(char))/2
        segment = min(result['segments'], key=lambda s: min((abs(sum(bounds(c))/2-center) for c in s['characters']),default=float('inf')))
        segment['characters'].append(char)
        segment['characters'].sort(key=lambda c:sum(bounds(c))/2)
        audit['additions'].append(dict(text=char['text'],confidence=char['confidence'],box=list(box)))
    return result, audit
