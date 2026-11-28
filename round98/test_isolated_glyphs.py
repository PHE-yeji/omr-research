import copy
import hashlib
import json
import unittest
from pathlib import Path
import cv2
from isolated_glyphs import supports
from interval_positions import propose, flat
from test_interval_positions import fixture, ROOT

class IsolatedGlyphTests(unittest.TestCase):
    def sample(self):
        row, raw, gray = fixture()
        proposed, _ = propose(row, gray)
        char = next(c for c in flat(proposed) if c['text'] == '不')
        entry = json.loads((ROOT/'round98/glyph-ocr-v1/results.json').read_text(encoding='utf-8'))[9]
        entry['image_sha256'] = hashlib.sha256(Path(entry['image']).read_bytes()).hexdigest()
        return entry, char, row, gray

    def test_actual_complete_crop_two_readings_support_original_interval_char(self):
        self.assertTrue(supports(*self.sample()))

    def test_erased_original_char_cannot_reuse_old_crop_reading(self):
        entry, char, row, gray = self.sample()
        gray[2333:2379,566:602] = 255
        self.assertFalse(supports(entry,char,row,gray))

    def test_crop_model_disagreement_blocks_attachment(self):
        entry, char, row, gray = self.sample()
        entry['raw'][1]['texts'] = ['木']
        self.assertFalse(supports(entry,char,row,gray))

    def test_low_crop_score_is_not_promoted_from_lyric_context(self):
        entry, char, row, gray = self.sample()
        entry['raw'][0]['scores'] = [.49]
        self.assertFalse(supports(entry,char,row,gray))

    def test_wrong_crop_position_is_rejected(self):
        entry, char, row, gray = self.sample()
        entry['crop_box'][0] += 1
        self.assertFalse(supports(entry,char,row,gray))

if __name__ == '__main__':
    unittest.main()
