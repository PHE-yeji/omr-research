"""Extra original-pixel row OCR evidence; no reference text in inference."""
import copy
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round77'), str(ROOT / 'round76'), str(ROOT / 'round75')]
from source_positions import refine_row
from source_glyph_groups import glyph_groups


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def overlap(a, b):
    x0, y0, x1, y1 = a
    a0, b0, a1, b1 = b
    intersection = max(0, min(x1, a1) - max(x0, a0)) * max(0, min(y1, b1) - max(y0, b0))
    union = (x1 - x0) * (y1 - y0) + (a1 - a0) * (b1 - b0) - intersection
    return intersection / union if union > 0 else 0


def cjk(text):
    return len(text) == 1 and '\u4e00' <= text <= '\u9fff'


def measured(gray, proof):
    x0, y0, x1, y1 = proof['box']
    if min(x0, y0) < 0 or x1 > gray.shape[1] or y1 > gray.shape[0]:
        return False
    ink = gray[y0:y1, x0:x1] < 150
    yy, xx = np.nonzero(ink)
    return bool(len(yy) == proof['ink_pixels'] and len(yy)
                and int(yy.max() - yy.min() + 1) == proof['height']
                and int(xx.max() - xx.min() + 1) == proof['width'])


def supports(row, raw, gray):
    if not row.get('mobile_view') or not row.get('server_view'):
        return []
    assert raw['case']['box'] == row['box']
    source = Path(row['spacing_view']['source'])
    assert raw['case']['source_sha256'] == row['spacing_view']['source_sha256'] == sha(source)
    views = []
    for name in ['mobile_view', 'server_view']:
        p = Path(row[name]['view']).with_name('row.json')
        original = load(p)
        assert original['spacing_view']['source_sha256'] == sha(source)
        views.append((p, refine_row(original, gray)))
    full = copy.deepcopy(row)
    full['top'], full['bottom'] = row['box'][1], row['box'][3]
    groups = glyph_groups(gray, full)
    bound = []
    for line in raw['word_boxes']:
        for text, confidence, points in line:
            if not cjk(text):
                continue
            center = float(np.asarray(points)[:, 0].mean()) + row['box'][0]
            height = row['box'][3] - row['box'][1]
            ranked = sorted((abs(g['x'] - center) / height, i) for i, g in enumerate(groups))
            if not ranked or ranked[0][0] > .65 or len(ranked) > 1 and ranked[1][0] - ranked[0][0] < .2:
                continue
            bound.append({'text': text, 'confidence': float(confidence),
                          'ctc_box_in_crop': points, 'group_index': ranked[0][1],
                          'ctc_center_in_source': center})
    result = []
    for token in [c for s in row['segments'] for c in s['characters']]:
        proof = token.get('source_glyph_proof')
        if not proof or not cjk(token['text']) or not .4 <= token['confidence'] < .85 or not measured(gray, proof):
            continue
        matches = [(i, g) for i, g in enumerate(groups) if overlap(proof['box'], g['box']) >= .75]
        if len(matches) != 1:
            continue
        gi, glyph = matches[0]
        oldbox, newbox = proof['box'], glyph['box']
        if not (newbox[0] <= oldbox[0] < oldbox[2] <= newbox[2]
                and newbox[1] <= oldbox[1] < oldbox[3] <= newbox[3]):
            continue
        observations = [b for b in bound if b['group_index'] == gi]
        if len(observations) != 1 or observations[0]['text'] != token['text'] or observations[0]['confidence'] < .9:
            continue
        compacted = []
        for path, view in views:
            other = [c for s in view['segments'] for c in s['characters']
                     if c.get('source_glyph_proof') and overlap(c['source_glyph_proof']['box'], oldbox) >= .75]
            if len(other) != 1 or other[0]['text'] != token['text'] or other[0]['confidence'] < .4:
                break
            compacted.append({'path': str(path), 'sha256': sha(path),
                              'text': other[0]['text'], 'score': other[0]['confidence'],
                              'source_box': other[0]['source_glyph_proof']['box']})
        if len(compacted) != 2:
            continue
        result.append({'original_text': token['text'], 'original_box': token['box'],
                       'original_glyph_proof': proof,
                       'original_ocr_score': token['confidence'],
                       'uncompressed_ocr_score': observations[0]['confidence'],
                       'uncompressed_ctc': observations[0], 'source_glyph_proof': glyph,
                       'compacted_support': compacted,
                       'same_source_and_related_models_not_statistically_independent': True,
                       'scores_not_calibrated_probabilities': True,
                       'source_pixels_not_modified': True})
    return result


def read_original_row(source, row, out, ocr_engine):
    """The source crop is neither resized nor compacted before OCR."""
    import cv2
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    source = Path(source).resolve()
    before = sha(source)
    gray = cv2.imread(str(source), 0)
    x0, y0, x1, y1 = row['box']
    crop = gray[y0:y1, x0:x1]
    image = out / 'original-row.png'
    cv2.imwrite(str(image), crop)
    answer = ocr_engine(crop, use_det=False, use_cls=False, use_rec=True)
    h, w = crop.shape
    quads = np.asarray([[[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]]], dtype=np.float32)
    boxes = []
    if answer.txts:
        for line in ocr_engine.calc_word_boxes(answer.imgs, quads, answer):
            boxes.append([[text, float(score), points.tolist() if hasattr(points, 'tolist') else points]
                          for text, score, points in line])
    result = {'case': {'source': str(source), 'source_sha256': before,
                       'box': row['box'], 'image': str(image.resolve()),
                       'image_sha256': sha(image), 'source_pixels_unchanged': True},
              'texts': list(answer.txts or []),
              'scores': list(map(float, answer.scores)), 'word_boxes': boxes,
              'word_boxes_are_ctc_estimates_not_source_ink': True}
    assert sha(source) == before
    path = out / 'reading.json'
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return result, path


def extract(rows_path, out):
    import cv2
    import importlib.util
    sys.path.insert(0, str(ROOT / 'round89'))
    spec = importlib.util.spec_from_file_location('source_ocr_engine89_raw94', ROOT / 'round89/extract_lyrics.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data = load(rows_path)
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = Path(data['source']['image'])
    assert sha(source) == data['source']['sha256']
    gray = cv2.imread(str(source), 0)
    model = None
    evidence = []
    for row in data['rows']:
        eligible = [c for s in row['segments'] for c in s['characters']
                    if cjk(c['text']) and c.get('source_glyph_proof') and .4 <= c['confidence'] < .85]
        if not eligible:
            continue
        if model is None:
            model = module.engine(True)
        raw, path = read_original_row(source, row, out / f'row-{row["row_id"]:03}', model)
        accepted = supports(row, raw, gray)
        evidence.append({'row_id': row['row_id'], 'raw': str(path.resolve()),
                         'raw_sha256': sha(path), 'support': accepted})
        (out / 'progress.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'row': row['row_id'], 'eligible': len(eligible),
                          'supports': [s['original_text'] for s in accepted]}, ensure_ascii=False), flush=True)
    result = {'rows': evidence, 'source_rows': str(Path(rows_path).resolve()),
              'source_rows_sha256': sha(rows_path), 'source': data['source'],
              'reference_text_used': False, 'original_ocr_changed': False,
              'full_lyric_accuracy_verified': False}
    (out / 'evidence.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rows', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    extract(args.rows, args.out)
