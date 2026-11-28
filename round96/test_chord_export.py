import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as E

import cv2

from chord_export import prepare
from native_music import ROOT


def example(work='jiewo', page=5):
    directory = ROOT / f'round95/current-exports32-v1/{work}/page-{page:02}'
    audit = json.loads((directory / 'audit.json').read_text(encoding='utf-8'))
    return Path(audit['case']), directory / 'candidate.musicxml', Path(audit['geometry_dir']) / 'segmentation.json'


class ChordExportTests(unittest.TestCase):
    def test_full_current_bar_preserves_four_quarter_attacks_and_last_dyad(self):
        root, audit = prepare(*example())
        measure = root.findall('part')[1].findall('measure')[5]
        notes = [n for n in measure.findall('note') if n.find('rest') is None]
        self.assertEqual([(n.findtext('pitch/step'), n.findtext('pitch/octave'),
                           n.find('chord') is not None) for n in notes],
                         [('C', '4', False), ('C', '4', False), ('E', '4', True),
                          ('C', '4', False), ('E', '4', True),
                          ('C', '4', False), ('E', '4', True)])
        self.assertEqual(len(audit['new_notes']), 2)

    def test_existing_lyrics_and_old_pitches_remain_in_source_order(self):
        args = example()
        before = E.parse(args[1]).getroot()
        after, audit = prepare(*args)
        self.assertEqual([E.tostring(n) for n in before.findall('.//lyric')],
                         [E.tostring(n) for n in after.findall('.//lyric')])
        new_ordinals = {n['ordinal'] for n in audit['new_notes']}
        kept = [n for i, n in enumerate(after.findall('.//note')) if i not in new_ordinals]
        self.assertEqual([E.tostring(n.find('pitch')) if n.find('pitch') is not None else None for n in before.findall('.//note')],
                         [E.tostring(n.find('pitch')) if n.find('pitch') is not None else None for n in kept])

    def test_existing_shared_stem_members_are_not_serialized_as_new_attacks(self):
        root, audit = prepare(*example('chishui', 8))
        self.assertEqual(len(audit['changes']), 1)
        self.assertEqual(audit['changes'][0]['part'], 3)
        self.assertEqual(audit['changes'][0]['measure'], 4)
        self.assertEqual(audit['new_notes'], [])

    def test_second_application_keeps_new_source_notes_without_duplication(self):
        for args in [example(), example('chishui', 8)]:
            first, initial = prepare(*args)
            with tempfile.TemporaryDirectory() as directory:
                candidate = Path(directory) / 'candidate.musicxml'
                E.ElementTree(first).write(candidate, encoding='utf-8', xml_declaration=True)
                try:
                    second, audit = prepare(args[0], candidate, args[2])
                except AssertionError:
                    self.fail('Already source-repaired candidate cannot be replayed idempotently')
            self.assertEqual(audit['changes'], [])
            self.assertEqual(audit['new_notes'], [])
            self.assertEqual(E.tostring(first), E.tostring(second))

    def test_erasing_restored_final_bodies_withholds_native_delta(self):
        args = example()
        before = E.parse(args[1]).getroot()
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        gray[2298:2333, 765:790] = 255
        try:
            after, audit = prepare(*args, gray=gray)
        except AssertionError:
            self.fail('Missing physical source evidence must withhold repair and preserve the page')
        self.assertEqual(audit['new_notes'], [])
        self.assertEqual(audit['changes'], [])
        self.assertEqual(E.tostring(before), E.tostring(after))

    def test_missing_independent_heads_cannot_restore_native_clipped_notes(self):
        args = example()
        geometry = json.loads(args[2].read_text(encoding='utf-8'))
        geometry['heads'] = [h for h in geometry['heads']
                             if abs(h['center'][0] - 778) > 25
                             or not 2290 < h['center'][1] < 2340]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'segmentation.json'
            path.write_text(json.dumps(geometry), encoding='utf-8')
            try:
                after, audit = prepare(args[0], args[1], path)
            except AssertionError:
                self.fail('Missing independent new-note heads must withhold source repair')
        self.assertEqual(audit['new_notes'], [])
        self.assertEqual(audit['changes'], [])

    def test_altered_clock_cannot_pass_repeated_source_identity_guard(self):
        args = example('chishui', 8)
        first, audit = prepare(*args)
        measure = first.findall('part')[2].findall('measure')[3]
        clock = measure.find('backup/duration')
        self.assertIsNotNone(clock)
        clock.text = str(int(clock.text) + 1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.musicxml'
            E.ElementTree(first).write(path, encoding='utf-8', xml_declaration=True)
            with self.assertRaises(AssertionError):
                prepare(args[0], path, args[2])


if __name__ == '__main__':
    unittest.main()
