import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as E

import cv2

from glyph_scope_lyrics import attach, ROOT


def example(work='chishui', page=8):
    directory = ROOT / f'round90/current-exports32-v1/{work}/page-{page:02}'
    audit = json.loads((directory / 'audit.json').read_text(encoding='utf-8'))
    return (Path(audit['case']), directory / 'candidate.musicxml',
            Path(audit['geometry_dir']) / 'segmentation.json',
            Path(audit['geometry_dir']) / 'systems.json', Path(audit['rows']))


class ScopeTests(unittest.TestCase):
    def test_complete_original_glyph_recovers_two_missing_source_characters(self):
        root, audit = attach(*example())
        observed = {(a['source_row_id'], a['text']) for a in audit['additions']}
        self.assertIn((0, '席,'), observed)
        self.assertIn((2, '真'), observed)

    def test_overlapping_existing_source_glyph_is_not_a_second_syllable(self):
        args = example('yingshanhong', 1)
        before = E.parse(args[1]).getroot()
        after, audit = attach(*args)
        self.assertEqual(audit['additions'], [])
        self.assertEqual(E.tostring(before), E.tostring(after))

    def test_erased_glyph_withholds_only_its_recovery(self):
        args = example()
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        gray[447:489, 1183:1222] = 255
        root, audit = attach(*args, gray=gray)
        observed = {(a['source_row_id'], a['text']) for a in audit['additions']}
        self.assertNotIn((2, '真'), observed)
        self.assertIn((0, '席,'), observed)

    def test_incorrect_ink_proof_cannot_be_promoted(self):
        args = example()
        data = json.loads(args[4].read_text(encoding='utf-8'))
        for row in data['rows']:
            for segment in row['segments']:
                for char in segment['characters']:
                    proof = char.get('source_glyph_proof', {})
                    if proof.get('box') == [1183, 447, 1222, 488]:
                        proof['ink_pixels'] += 1
        with tempfile.TemporaryDirectory() as directory:
            rows = Path(directory) / 'rows.json'
            rows.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            root, audit = attach(*args[:4], rows)
        self.assertNotIn((2, '真'), {(a['source_row_id'], a['text']) for a in audit['additions']})

    def test_erasing_actual_notehead_withholds_recovered_character(self):
        args = example()
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        gray[348:371, 1188:1218] = 255
        root, audit = attach(*args, gray=gray)
        observed = {(a['source_row_id'], a['text']) for a in audit['additions']}
        self.assertNotIn((2, '真'), observed)
        self.assertIn((0, '席,'), observed)

    def test_absent_independent_head_withholds_recovered_character(self):
        args = example()
        geometry = json.loads(args[2].read_text(encoding='utf-8'))
        geometry['heads'] = [h for h in geometry['heads']
                             if abs(h['center'][0] - 1202.55) > 20
                             or abs(h['center'][1] - 359.05) > 20]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'segmentation.json'
            path.write_text(json.dumps(geometry), encoding='utf-8')
            root, audit = attach(args[0], args[1], path, *args[3:])
        self.assertNotIn((2, '真'), {(a['source_row_id'], a['text']) for a in audit['additions']})

    def test_second_application_is_idempotent(self):
        args = example()
        first, audit = attach(*args)
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory) / 'candidate.musicxml'
            E.ElementTree(first).write(candidate, encoding='utf-8', xml_declaration=True)
            second, audit = attach(args[0], candidate, *args[2:])
        self.assertEqual(audit['additions'], [])
        self.assertEqual(E.tostring(first), E.tostring(second))

    def test_same_source_glyph_bound_elsewhere_cannot_be_duplicated(self):
        args = example()
        source_sha = hashlib.sha256((args[0] / 'source.png').read_bytes()).hexdigest()
        payload = json.dumps([source_sha, 0, [[379, 215], [448, 215],
                                             [448, 258], [379, 258]], 543, '1'], sort_keys=True)
        identifier = 'source-page-lyric-' + hashlib.sha256(payload.encode()).hexdigest()[:20]
        root = E.parse(args[1]).getroot()
        lyric = E.SubElement(root.findall('.//note')[1], 'lyric', {'id': identifier, 'number': '1'})
        E.SubElement(lyric, 'text').text = '席,'
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory) / 'candidate.musicxml'
            E.ElementTree(root).write(candidate, encoding='utf-8', xml_declaration=True)
            try:
                after, audit = attach(args[0], candidate, *args[2:])
            except AssertionError:
                self.fail('A conflicting source glyph must be reported without aborting the whole page')
        self.assertNotIn((0, '席,'), {(a['source_row_id'], a['text']) for a in audit['additions']})
        self.assertTrue(any(r['reason'] == 'same_source_glyph_already_bound_to_different_attack'
                            for r in audit['review']))

    def test_existing_music_and_lyrics_are_unchanged(self):
        args = example()
        before = E.parse(args[1]).getroot()
        after, audit = attach(*args)
        identifiers = {a['id'] for a in audit['additions']}
        for note in after.findall('.//note'):
            for lyric in note.findall('lyric'):
                if lyric.get('id') in identifiers:
                    note.remove(lyric)
        self.assertEqual(E.tostring(before), E.tostring(after))


if __name__ == '__main__':
    unittest.main()
