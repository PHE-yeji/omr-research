import base64
import io
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as E

import cv2
import mido
import verovio

from source_tremolo_export import prepare, ROOT


def example(work='chishui', page=1):
    path = ROOT / f'round94/current-exports32-v2/{work}/page-{page:02}'
    audit = json.loads((path / 'audit.json').read_text(encoding='utf-8'))
    return Path(audit['case']), path / 'candidate.musicxml'


class NewPageTremoloTests(unittest.TestCase):
    def test_new_page_candidate_recovers_three_source_strokes(self):
        root, audit = prepare(*example())
        self.assertEqual(len(audit['changes']), 1)
        self.assertEqual([(t.get('type'), t.text) for t in root.findall('.//tremolo')],
                         [('start', '3'), ('stop', '3')])

    def test_both_second_source_pairs_reach_current_page_pipeline(self):
        root, audit = prepare(*example('yingshanhong', 1))
        self.assertEqual([c['measure'] for c in audit['changes']], [9, 12])
        self.assertEqual(len(root.findall('.//tremolo')), 4)

    def test_original_pitches_lyrics_and_note_count_are_exact(self):
        args = example()
        before = E.parse(args[1]).getroot()
        after, audit = prepare(*args)
        for tag in ['pitch', 'lyric']:
            self.assertEqual([E.tostring(n) for n in before.findall('.//' + tag)],
                             [E.tostring(n) for n in after.findall('.//' + tag)])
        self.assertEqual(len(before.findall('.//note')), len(after.findall('.//note')))

    def test_actual_stroke_erasure_withholds_tremolo(self):
        args = example()
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        gray[1460:1535, 410:578] = 255
        after, audit = prepare(*args, gray=gray)
        self.assertEqual(audit['changes'], [])

    def test_filled_in_hollow_note_bodies_withhold_tremolo(self):
        args = example()
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        cv2.ellipse(gray, (337, 1619), (12, 8), -20, 0, 360, 0, -1)
        cv2.ellipse(gray, (627, 1553), (12, 8), -20, 0, 360, 0, -1)
        after, audit = prepare(*args, gray=gray)
        self.assertEqual(audit['changes'], [])

    def test_second_stage_application_is_idempotent(self):
        args = example()
        first, audit = prepare(*args)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.musicxml'
            E.ElementTree(first).write(path, encoding='utf-8', xml_declaration=True)
            second, audit = prepare(args[0], path)
        self.assertEqual(audit['changes'], [])
        self.assertEqual(E.tostring(first), E.tostring(second))

    def test_actual_import_preserves_double_tremolo_notation(self):
        root, audit = prepare(*example())
        tk = verovio.toolkit()
        tk.setOptions({'inputFrom': 'musicxml'})
        self.assertTrue(tk.loadData(E.tostring(root, encoding='unicode')))
        mei = E.fromstring(tk.getMEI())
        tremolos = mei.findall('.//{http://www.music-encoding.org/ns/mei}fTrem')
        self.assertEqual(len(tremolos), 1)

    def test_existing_tremolo_cannot_hide_a_changed_source_pitch_role(self):
        args = example()
        first, audit = prepare(*args)
        note = next(n for n in first.findall('.//note')
                    if n.find('notations/ornaments/tremolo') is not None)
        note.find('voice').text = '99'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.musicxml'
            E.ElementTree(first).write(path, encoding='utf-8', xml_declaration=True)
            with self.assertRaises(AssertionError):
                prepare(args[0], path)


if __name__ == '__main__':
    unittest.main()
