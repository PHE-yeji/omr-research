"""Original one-pixel quantization boundary and negative OCR evidence control."""
import copy
import json
import sys
import unittest
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round89'))
from literal_one import annotate


class LiteralOneTests(unittest.TestCase):
    def example(self):
        base = ROOT / 'round89/fresh-taohua-p1-v1/source-lyrics'
        row = json.loads((base / 'rows.json').read_text(encoding='utf-8'))['rows'][1]
        server = json.loads((base / 'row-001/server/row.json').read_text(encoding='utf-8'))
        image = cv2.imread(str(ROOT / 'round72/pages/taohua/page-01/source.png'), 0)
        return row, server, image

    def test_actual_one_supported_by_pixel_ceil_and_second_ocr(self):
        row, server, image = self.example()
        result = annotate(row, server, image)
        char = next(c for s in result['segments'] for c in s['characters'] if c['text'] == '一')
        self.assertIn('source_horizontal_text_support', char)
        support = char['source_horizontal_text_support']
        self.assertTrue(support['requires_two_original_ocr_views'])
        self.assertEqual(support['integer_pixel_height_limit'], 8)

    def test_missing_other_decoder_vote_withholds_quantized_stroke(self):
        row, server, image = self.example()
        server = copy.deepcopy(server)
        for segment in server['segments']:
            segment['characters'] = [c for c in segment['characters'] if c['text'] != '一']
        result = annotate(row, server, image)
        char = next(c for s in result['segments'] for c in s['characters'] if c['text'] == '一')
        self.assertNotIn('source_horizontal_text_support', char)


if __name__ == '__main__':
    unittest.main()
