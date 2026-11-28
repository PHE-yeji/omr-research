import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

import cv2

from interval_positions import refine_row, propose

ROOT = Path(__file__).resolve().parents[1]
load = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))

def fixture():
    data = load(ROOT / 'round98/position-diagnosis-v1.json')
    gray = cv2.imread(str(ROOT / 'round73/copisteria-first-v1/jiewo/page-05/source.png'), 0)
    return data['row'], load(data['views']['mobile_view']['rawpath']), gray

def chars(row):
    return [c for s in row['segments'] for c in s['characters']]

class IntervalPositionTests(unittest.TestCase):
    def test_wide_ctc_interval_binds_unique_actual_glyph_despite_off_center(self):
        row, raw, gray = fixture()
        actual = refine_row(raw, gray)
        recovered = [(c['text'], c['source_glyph_proof']['box']) for c in chars(actual)
                     if c.get('source_interval_position_proof')]
        self.assertEqual(recovered, [('不', [569,2342,599,2369]),
                                    ('喻', [885,2342,914,2369]),
                                    ('啊', [1837,2342,1866,2369])])

    def test_two_source_glyphs_inside_one_ctc_interval_are_ambiguous(self):
        row, raw, gray = fixture()
        raw['segments'][0]['characters'][0]['box'] = [[480,2333],[710,2333],[710,2379],[480,2379]]
        actual = refine_row(raw, gray)
        self.assertFalse(any(c['text'] == '不' and c.get('source_interval_position_proof') for c in chars(actual)))

    def test_erased_source_glyph_is_not_recovered(self):
        row, raw, gray = fixture()
        gray[2333:2379,1834:1869] = 255
        actual = refine_row(raw, gray)
        self.assertFalse(any(c['text'] == '啊' for c in chars(actual)))

    def test_two_recognized_characters_cannot_claim_one_glyph(self):
        row, raw, gray = fixture()
        token = copy.deepcopy(raw['segments'][0]['characters'][-1])
        token['text'] = '哦'
        raw['segments'][0]['characters'].append(token)
        actual = refine_row(raw, gray)
        self.assertFalse(any(c['text'] in ['啊','哦'] for c in chars(actual)))

    def test_proposal_requires_matching_original_two_views(self):
        row, raw, gray = fixture()
        actual, audit = propose(row, gray)
        self.assertEqual([(c['text'],c['confidence']) for c in chars(actual)
                          if c.get('source_interval_position_proof')],
                         [('不',.99327),('喻',.96228),('啊',.99465)])
        self.assertEqual([c for c in chars(actual) if not c.get('source_interval_position_proof')], chars(row))
        self.assertEqual(len(audit['additions']), 3)

    def test_missing_pair_view_cannot_recover(self):
        row, raw, gray = fixture()
        row.pop('server_view')
        actual, audit = propose(row, gray)
        self.assertEqual(actual, row)
        self.assertEqual(audit['additions'], [])

    def test_refined_crop_margin_may_change_without_changing_source_glyphs(self):
        row, raw, gray = fixture()
        row['box'][0] -= 20
        actual, audit = propose(row, gray)
        self.assertEqual([c['text']for c in chars(actual) if c.get('source_interval_position_proof')],['不','喻','啊'])

    def test_disagreeing_raw_view_does_not_recover_a_character(self):
        row, raw, gray = fixture()
        server = load(Path(row['server_view']['view']).with_name('row.json'))
        server['segments'][0]['characters'][-1]['text'] = '哦'
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            (target/'row.json').write_text(json.dumps(server,ensure_ascii=False),encoding='utf-8')
            row['server_view']['view'] = str(target/'compacted.png')
            actual, audit = propose(row,gray)
        self.assertFalse(any(c['text']=='啊' and c.get('source_interval_position_proof')for c in chars(actual)))

if __name__ == '__main__':
    unittest.main()
