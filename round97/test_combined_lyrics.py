import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as E

import cv2

from combined_lyrics import attach, ROOT


def example():
    directory = ROOT / 'round96/current-exports32-v2/jiewo/page-05'
    a = json.loads((directory / 'audit.json').read_text(encoding='utf-8'))
    return (Path(a['case']), directory / 'candidate.musicxml',
            Path(a['geometry_dir']) / 'segmentation.json',
            Path(a['geometry_dir']) / 'systems.json', Path(a['rows']))


class CombinedLyricTests(unittest.TestCase):
    def test_original_glyph_attaches_to_restored_source_attack(self):
        after, audit = attach(*example())
        selected = [x for x in audit['additions'] if x['source_row_id'] == 5]
        self.assertEqual([(x['text'], x['ordinal'], x['source_symbol'], x['part'], x['verse'])
                          for x in selected], [('而', 48, 246, 2, '1')])
        self.assertEqual(after.findall('.//note')[48].findtext('lyric/text'), '而')
        self.assertFalse(after.findall('.//note')[49].findall('lyric'))

    def test_existing_music_and_lyrics_are_exact(self):
        args = example()
        before = E.parse(args[1]).getroot()
        after, audit = attach(*args)
        identifiers = {x['id'] for x in audit['additions']}
        for note in after.findall('.//note'):
            for lyric in note.findall('lyric'):
                if lyric.get('id') in identifiers:
                    note.remove(lyric)
        self.assertEqual(E.tostring(before), E.tostring(after))

    def test_low_score_neighbor_is_not_written_from_word_context(self):
        after, audit = attach(*example())
        self.assertNotIn('言', [x['text'] for x in audit['additions'] if x['source_row_id'] == 5])

    def test_erased_character_withholds_new_lyric(self):
        args = example()
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        gray[2342:2370, 764:793] = 255
        after, audit = attach(*args, gray=gray)
        self.assertNotIn('而', [x['text'] for x in audit['additions'] if x['source_row_id'] == 5])

    def test_erased_restored_notehead_withholds_new_lyric(self):
        args = example()
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        gray[2314:2333, 766:789] = 255
        after, audit = attach(*args, gray=gray)
        self.assertNotIn('而', [x['text'] for x in audit['additions'] if x['source_row_id'] == 5])

    def test_idempotence_preserves_current_source_id_after_insertions(self):
        args = example()
        first, initial = attach(*args)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.musicxml'
            E.ElementTree(first).write(path, encoding='utf-8', xml_declaration=True)
            second, again = attach(args[0], path, *args[2:])
        self.assertEqual(again['additions'], [])
        self.assertEqual(E.tostring(first), E.tostring(second))

    def test_same_glyph_bound_elsewhere_is_not_duplicated(self):
        args = example()
        root = E.parse(args[1]).getroot()
        payload = json.dumps([hashlib.sha256((args[0] / 'source.png').read_bytes()).hexdigest(),
                              5, [[764, 2342], [792, 2342], [792, 2369], [764, 2369]], 54, '1'], sort_keys=True)
        identifier = 'source-page-lyric-' + hashlib.sha256(payload.encode()).hexdigest()[:20]
        lyric = E.SubElement(root.findall('.//note')[45], 'lyric', {'id': identifier, 'number': '1'})
        E.SubElement(lyric, 'text').text = '而'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.musicxml'
            E.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)
            after, audit = attach(args[0], path, *args[2:])
        self.assertFalse(after.findall('.//note')[48].findall('lyric'))
        self.assertTrue(any(x['reason'] == 'same_source_glyph_already_bound_to_different_attack'
                            for x in audit['review']))

    def test_missing_independent_merged_region_withholds_new_lyric(self):
        args = example()
        geometry = json.loads(args[2].read_text(encoding='utf-8'))
        geometry['heads'] = [h for h in geometry['heads']
                             if abs(h['center'][0] - 778) > 30
                             or not 2290 < h['center'][1] < 2340]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'segmentation.json'
            path.write_text(json.dumps(geometry), encoding='utf-8')
            after, audit = attach(args[0], args[1], path, *args[3:])
        self.assertNotIn('而', [x['text'] for x in audit['additions'] if x['source_row_id'] == 5])

    def test_wrong_current_voice_cannot_use_a_source_glyph_identity(self):
        args = example()
        root = E.parse(args[1]).getroot()
        root.findall('.//note')[48].find('voice').text = '99'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.musicxml'
            E.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)
            with self.assertRaises(AssertionError):
                attach(args[0], path, *args[2:])

    def test_conflicting_saved_server_character_cannot_add_new_lyric(self):
        args = example()
        data = json.loads(args[4].read_text(encoding='utf-8'))
        row = data['rows'][5]
        original = Path(row['server_view']['view']).with_name('row.json')
        raw = json.loads(original.read_text(encoding='utf-8'))
        for segment in raw['segments']:
            for char in segment['characters']:
                if char['text'] == '而':
                    char['text'] = '面'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'row.json').write_text(json.dumps(raw, ensure_ascii=False), encoding='utf-8')
            row['server_view']['view'] = str(path / 'compacted.png')
            rows = path / 'rows.json'
            rows.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            after, audit = attach(*args[:4], rows)
        self.assertNotIn('而', [x['text'] for x in audit['additions'] if x['source_row_id'] == 5])

    def test_existing_target_lyric_is_preserved(self):
        args = example()
        root = E.parse(args[1]).getroot()
        lyric = E.SubElement(root.findall('.//note')[48], 'lyric', {'number': '1'})
        E.SubElement(lyric, 'text').text = '保留'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.musicxml'
            E.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)
            after, audit = attach(args[0], path, *args[2:])
        self.assertEqual(after.findall('.//note')[48].findtext('lyric/text'), '保留')
        self.assertEqual(audit['additions'], [])

    def test_merged_region_requires_the_actual_common_stem(self):
        from native_music import new_body_plan
        args = example()
        plan = new_body_plan(args[0], args[2], {246})
        groups = [g for g in plan['proposals'] if any(b['symbol'] == 246 for b in g['bodies'])]
        self.assertEqual(len(groups), 1)
        g = groups[0]
        stem = g['source_cluster']['actual_common_stem']
        y = (stem['free_y'] + min(b['head']['center'][1] for b in g['bodies'])) / 2
        x, u = stem['x'], g['unit']
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        gray[round(y - .3 * u):round(y + .3 * u), round(x - .4 * u):round(x + .4 * u)] = 255
        after, audit = attach(*args, gray=gray)
        self.assertNotIn('而', [a['text'] for a in audit['additions'] if a['source_row_id'] == 5])


if __name__ == '__main__':
    unittest.main()
