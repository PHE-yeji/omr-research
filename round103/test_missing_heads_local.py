"""Local-data regressions. Never run these as data-free GitHub CI tests."""
import copy
import json
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as E

import numpy as np
from PIL import Image
from missing_heads import recover

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round73'))
from copisteria_replay import reading
from copisteria import front, write
sys.path.insert(0, str(ROOT / 'round100'))
from evaluate import events, signature

load = lambda p: json.loads(Path(p).read_text(encoding='utf8'))


def reconstruct(case, alternate, geometry):
    layout = load(case / 'layout.json'); tokens = load(case / 'source.reading.json')['tokens']
    # Historical alternate diagnostics name their token file reading.json.
    token_file = alternate / 'source.reading.json'
    if not token_file.exists(): token_file = alternate / 'reading.json'
    pixels = np.asarray(Image.open(case / 'source.png').convert('L'))
    updated, new_tokens, audit = recover(layout, tokens, load(alternate / 'layout.json'),
                                         load(token_file)['tokens'], load(geometry / 'segmentation.json')['heads'], pixels)
    rd = reading(case)
    for s in updated['syms'][len(layout['syms']):]:
        rd.layout.syms.append(front.Sym(**{**s, 'post': {int(k): v for k, v in s['post'].items()}}))
    rd.tok = {int(k): v for k, v in new_tokens.items()}
    return rd, audit, pixels


class LocalMissingHeadTests(unittest.TestCase):
    def test_all_six_native_based_vocal_readings_match_independent_pitch_onset_duration_reference(self):
        reference = load(ROOT / 'round100/evaluation-only/vocal-reference-v2.json')
        for page, (first, last) in enumerate(reference['page_measures'], 1):
            a = load(ROOT / f'round100/first-pass-v1/page-{page:02}/export/audit.json')
            rd, audit, _ = reconstruct(Path(a['case']), ROOT / f'round102/exports3072-v1/page-{page:02}/first-prediction', Path(a['geometry_dir']))
            actual = events(E.fromstring(write.write(rd)).find('part'))
            self.assertEqual(len(actual), last - first + 1)
            for i, measure in enumerate(range(first, last + 1)):
                self.assertEqual([signature(n) for n in actual[i]],
                                 [signature(n) for n in reference['measures'][str(measure)]], (page, measure))

    def test_native_correct_natural_is_not_replaced_by_wrong_alternate_flat(self):
        page = next(p for p in load(ROOT / 'round99/current-exports32-v1/results.json')['pages']
                    if p['work'] == 'new-clean-2-4')
        a = load(Path(page['candidate']).with_name('audit.json')); case = Path(a['case'])
        alternate = ROOT / 'round102/old-controls32-v1/new-clean-2-4/page-01'
        rd, audit, _ = reconstruct(case, alternate, Path(a['geometry_dir']))
        actual = events(E.fromstring(write.write(rd)).find('part'))
        bad = events(E.parse(alternate / 'source.musicxml').getroot().find('part'))
        self.assertEqual(actual[2][2]['pitch'], 'B4')
        self.assertEqual(bad[2][2]['pitch'], 'B(-1)4')
        self.assertEqual(audit['added'], [])
        self.assertEqual(write.write(rd), (case / 'source.musicxml').read_text(encoding='utf8'))

    def test_erased_real_missing_vocal_head_is_not_recovered(self):
        a = load(ROOT / 'round100/first-pass-v1/page-05/export/audit.json'); case = Path(a['case'])
        alternate = ROOT / 'round102/exports3072-v1/page-05/first-prediction'
        _, audit, pixels = reconstruct(case, alternate, Path(a['geometry_dir']))
        native_layout = load(case / 'layout.json'); alternate_layout = load(alternate / 'layout.json')
        proof = next(p for p in audit['added'] if native_layout['staves'][p['native_staff']]['pos'] == 0)
        erased = pixels.copy(); x0, y0, x1, y1 = proof['box']
        erased[int(y0)-2:int(y1)+3, int(x0)-2:int(x1)+3] = 255
        result = recover(native_layout, load(case / 'source.reading.json')['tokens'], alternate_layout,
                         load(alternate / 'source.reading.json')['tokens'],
                         load(Path(a['geometry_dir']) / 'segmentation.json')['heads'], erased)[2]
        self.assertNotIn(proof['alternate_id'], [p['alternate_id'] for p in result['added']])


if __name__ == '__main__':
    unittest.main()
