import copy
import json
import unittest
from pathlib import Path

import cv2

from uncompressed_rows import supports, ROOT


def example():
    audit = json.loads((ROOT / 'round93/current-exports32-v3/yingshanhong/page-02/audit.json').read_text(encoding='utf-8'))
    row = json.loads(Path(audit['rows']).read_text(encoding='utf-8'))['rows'][0]
    raw = json.loads((ROOT / 'round92/uncompacted-source-characters-v3/yingshanhong-p2-r0.json').read_text(encoding='utf-8'))
    gray = cv2.imread(str(Path(audit['case']) / 'source.png'), 0)
    return row, raw, gray


class UncompressedTests(unittest.TestCase):
    def test_original_row_character_score_binds_complete_source_glyph(self):
        items = supports(*example())
        selected = [s for s in items if s['original_text'] == '来']
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]['source_glyph_proof']['box'], [1849, 353, 1878, 392])
        self.assertEqual(selected[0]['source_glyph_proof']['ink_pixels'], 323)
        self.assertEqual(selected[0]['uncompressed_ocr_score'], .95822)
        self.assertEqual(selected[0]['original_ocr_score'], .65339)

    def test_high_row_score_cannot_replace_low_character_score(self):
        row, raw, gray = example()
        raw['scores'] = [.99999]
        for line in raw['word_boxes']:
            for c in line:
                if c[0] == '来':
                    c[1] = .2
        self.assertEqual(supports(row, raw, gray), [])

    def test_disagreeing_character_is_not_invented_from_context(self):
        row, raw, gray = example()
        for line in raw['word_boxes']:
            for c in line:
                if c[0] == '来':
                    c[0] = '米'
        self.assertEqual(supports(row, raw, gray), [])

    def test_erased_original_glyph_withholds_evidence(self):
        row, raw, gray = example()
        gray[352:395, 1849:1878] = 255
        self.assertEqual(supports(row, raw, gray), [])

    def test_displaced_ctc_box_cannot_bind_unrelated_ink(self):
        row, raw, gray = example()
        for line in raw['word_boxes']:
            for c in line:
                if c[0] == '来':
                    c[2] = [[0, 0], [30, 0], [30, 43], [0, 43]]
        self.assertEqual(supports(row, raw, gray), [])

    def test_missing_second_compacted_model_support_rejects(self):
        row, raw, gray = example()
        row.pop('server_view')
        self.assertEqual(supports(row, raw, gray), [])


if __name__ == '__main__':
    unittest.main()
