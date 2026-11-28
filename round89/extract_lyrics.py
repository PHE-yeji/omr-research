"""Local OCR, physical lyric rows, paired OCR views and source glyph binding."""
import argparse
import hashlib
import json
import sys
import types
from pathlib import Path

import cv2
from rapidocr import RapidOCR
from rapidocr.utils.typings import OCRVersion, ModelType

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / p) for p in ['round78', 'round77', 'round76', 'round75', 'round72']]
from source_lyric_rows_v4 import find_rows
import source_lyric_spacing as spacing
from source_positions import refine_row
from source_cross_view_rows import fuse_row
from source_tight_text_band_v2 import refine as tight_band
from literal_one import annotate as annotate_literal_one


def engine(server=False):
    params = {'EngineConfig.onnxruntime.intra_op_num_threads': 2,
              'EngineConfig.onnxruntime.inter_op_num_threads': 2,
              'Det.limit_type': 'max', 'Det.limit_side_len': 2304,
              'Global.max_side_len': 4096, 'Global.text_score': 0.0,
              'Global.return_word_box': True, 'Global.return_single_char_box': True,
              'Global.log_level': 'warning', 'Global.font_path': 'C:/Windows/Fonts/msyh.ttc'}
    if server:
        params.update({'Rec.ocr_version': OCRVersion.PPOCRV5, 'Rec.model_type': ModelType.SERVER})
    return RapidOCR(params=params)


def recognize(source, row, output, ocr_engine):
    namespace = {**spacing.recognize_row.__globals__, 'engine': lambda: ocr_engine}
    private = types.FunctionType(spacing.recognize_row.__code__, namespace,
                                 spacing.recognize_row.__name__, spacing.recognize_row.__defaults__)
    return private(source, row, output)


def extract(image, geometry, out):
    image, geometry, out = Path(image).resolve(), Path(geometry).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    original_sha = sha(image)
    gray = cv2.imread(str(image), 0)
    mobile, server = engine(), engine(True)
    answer = mobile(str(image))
    lines = []
    if answer.txts is not None:
        for i, (text, score, box) in enumerate(zip(answer.txts, answer.scores, answer.boxes)):
            chars = []
            if len(answer.word_results) == len(answer.txts):
                for char, confidence, points in answer.word_results[i]:
                    chars.append({'text': char, 'confidence': float(confidence),
                                  'box': points.tolist() if hasattr(points, 'tolist') else points})
            lines.append({'id': i, 'text': text, 'confidence': float(score),
                          'box': box.tolist(), 'characters': chars})
    ocr = {'source': {'image': str(image), 'sha256': original_sha}, 'lines': lines,
           'not_all_text_is_lyrics': True, 'source_text_verified': False}
    (out / 'page-ocr.json').write_text(json.dumps(ocr, ensure_ascii=False, indent=2), encoding='utf-8')
    seg = json.loads(geometry.read_text(encoding='utf-8'))
    proposals = find_rows(gray, seg, ocr)
    (out / 'source-row-proposals.json').write_text(json.dumps(proposals, indent=2), encoding='utf-8')
    rows = []
    saved = spacing._engine
    try:
        spacing._engine = mobile
        for i, proposal in enumerate(proposals):
            target = out / f'row-{i:03}'
            first = recognize(image, proposal, target / 'mobile', mobile)
            second = recognize(image, proposal, target / 'server', server)
            base = refine_row(first, gray)
            fused = fuse_row(base, first, second, gray, target / 'fused')
            final = tight_band(gray, fused, target / 'tight-band')
            final = annotate_literal_one(final, second, gray, server)
            rows.append(final)
            (out / 'progress.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps({'row': i, 'staff': proposal['staff_index'], 'text': final['text']}, ensure_ascii=False), flush=True)
    finally:
        spacing._engine = saved
    assert sha(image) == original_sha
    result = {'source': {'image': str(image), 'sha256': original_sha}, 'rows': rows,
              'geometry': str(geometry), 'geometry_sha256': sha(geometry),
              'historical_ocr_rows_or_candidates_used': False, 'manual_transcription_used': False,
              'full_lyric_accuracy_verified': False, 'cross_view_scores_not_independent_probabilities': True}
    (out / 'rows.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'rows': len(rows), 'output': str(out / 'rows.json')}, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--geometry', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    extract(args.image, args.geometry, args.out)
