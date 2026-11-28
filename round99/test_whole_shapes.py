import json
import unittest
from pathlib import Path
import cv2
from whole_shapes import whole_body, ROOT

def fixture():
    case = ROOT/'round73/copisteria-first-v1/jiewo/page-05'
    layout = json.loads((case/'layout.json').read_text(encoding='utf-8'))
    gray = cv2.imread(str(case/'source.png'),0)
    return case,layout,gray

class WholeShapeTests(unittest.TestCase):
    def test_complete_ledger_whole_head_passes_same_shape_gates_with_precise_font_size(self):
        case, layout, gray = fixture()
        proof = whole_body(gray,layout['syms'][103],layout['staves'][7])
        self.assertIsNotNone(proof)
        self.assertGreater(proof['whole_shape']['expected_coverage'],.8)
        self.assertGreater(proof['whole_shape']['iou'],.7)
        self.assertGreater(proof['whole_shape']['iou']-proof['rival_iou'],.12)
        self.assertTrue(proof['actual_white_cavities'])

    def test_erased_whole_body_is_rejected(self):
        case, layout, gray = fixture()
        gray[2309:2337,886:919] = 255
        self.assertIsNone(whole_body(gray,layout['syms'][103],layout['staves'][7]))

    def test_filled_cavity_cannot_be_accepted_as_a_whole_note(self):
        case, layout, gray = fixture()
        gray[2324:2329,897:910] = 0
        self.assertIsNone(whole_body(gray,layout['syms'][103],layout['staves'][7]))

if __name__=='__main__':
    unittest.main()
