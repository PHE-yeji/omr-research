"""Private local-data regression; excluded from portable CI discovery pattern."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from xml.etree import ElementTree as E

import numpy as np
from PIL import Image
from revise_case import revise, load, sha
from owning_context import capture, reading, write
from tie_context import classify

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round100'))
from evaluate import events, signature


def source(page):
    case = ROOT / f'round103/source-gated-cases-v1/page-{page:02}'
    return case, Path(load(case / 'recovery-audit.json')['geometry_dir'])


class LocalTieTests(unittest.TestCase):
    def test_real_slur_reappears_and_only_one_tie_flag_changes_per_affected_page(self):
        for page, measure in [(2, 5), (5, 4)]:
            case, geometry = source(page)
            before = E.parse(case / 'source.musicxml').getroot()
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / 'new'; result = revise(case, geometry, out)
                self.assertEqual(len(result['changes']), 1)
                after = E.parse(out / 'source.musicxml').getroot()
                b = before.find('part').findall('measure')[measure-1]
                a = after.find('part').findall('measure')[measure-1]
                self.assertEqual(len(b.findall('.//tie')), 2)
                self.assertEqual(len(a.findall('.//tie')), 0)
                self.assertEqual(len(a.findall('.//slur')), 2)
                self.assertEqual([[signature(n) for n in m] for part in before.findall('part') for m in events(part)],
                                 [[signature(n) for n in m] for part in after.findall('part') for m in events(part)])
                old = load(case / 'source.reading.json')['tokens']; new = load(out / 'source.reading.json')['tokens']
                c = result['changes'][0]; new[str(c['start'])]['tie'] = c['old_tie']
                self.assertEqual(new, old)

    def test_actual_middle_head_and_curve_erasure_prevent_reclassification(self):
        case, geometry = source(5); ctx = capture(case)
        layout = load(case / 'layout.json'); tokens = load(case / 'source.reading.json')['tokens']
        heads = load(geometry / 'segmentation.json')['heads']; pixels = np.asarray(Image.open(case / 'source.png').convert('L'))
        proposed = classify(layout, tokens, ctx['kept_tie_pairs'], ctx['events'], heads, pixels)
        self.assertEqual(len(proposed), 1)
        for si in [*proposed[0]['interior'], proposed[0]['curve']]:
            erased = pixels.copy(); a,b,c,d = layout['syms'][si]['box']
            erased[int(b)-2:int(d)+3, int(a)-2:int(c)+3] = 255
            self.assertEqual(classify(layout, tokens, ctx['kept_tie_pairs'], ctx['events'], heads, erased), [])

    def test_real_adjacent_final_tie_is_preserved_bytewise(self):
        case, geometry = source(6)
        self.assertGreater(len(E.parse(case / 'source.musicxml').getroot().findall('.//tie')), 0)
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'new'; result=revise(case, geometry, out)
            self.assertEqual(result['changes'], [])
            self.assertEqual((case/'source.musicxml').read_bytes(), (out/'source.musicxml').read_bytes())

    def test_source_hash_mismatch_is_rejected(self):
        case, geometry = source(5)
        with tempfile.TemporaryDirectory() as tmp:
            wrong=Path(tmp)/'geometry'; wrong.mkdir()
            (wrong/'geometry-audit.json').write_text(json.dumps({'image_sha256':'0'*64}),encoding='utf8')
            with self.assertRaises(ValueError): revise(case, wrong, Path(tmp)/'out')

    def test_actual_midi_has_all_source_attacks_after_revision(self):
        from evaluate_midi import check
        reference=load(ROOT/'round100/evaluation-only/vocal-reference-v2.json')
        spans=load(ROOT/'round100/evaluation-only/vocal-spans-reference-v1.json')
        for page in [2,5]:
            case,geometry=source(page)
            with tempfile.TemporaryDirectory() as tmp:
                out=Path(tmp)/'new';revise(case,geometry,out)
                before=check(case/'source.musicxml',page,reference,spans)
                self.assertEqual(len(before['missing_or_ambiguous_attacks']),1)
                after=check(out/'source.musicxml',page,reference,spans)
                self.assertEqual(after['missing_or_ambiguous_attacks'],[])
                self.assertEqual(after['unexpected_attacks'],0)

    def test_reapplying_revision_is_idempotent(self):
        case,geometry=source(5)
        with tempfile.TemporaryDirectory() as tmp:
            one,two=Path(tmp)/'one',Path(tmp)/'two';revise(case,geometry,one);again=revise(one,geometry,two)
            self.assertEqual(again['changes'],[])
            self.assertEqual((one/'source.musicxml').read_bytes(),(two/'source.musicxml').read_bytes())


if __name__ == '__main__':
    unittest.main()
