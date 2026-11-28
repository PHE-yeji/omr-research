"""Known source-image controls for displaced parenthesized sung text."""
import sys
import tempfile
import json
import hashlib
import unittest
from pathlib import Path
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round90'))
from parenthesized_lyrics import attach


def example():
    base = ROOT / 'round89/fresh-yingshanhong-p2-v1'
    return (base / 'first-prediction', base / 'export/candidate.musicxml',
            base / 'independent-geometry/segmentation.json', base / 'independent-geometry/systems.json',
            base / 'source-lyrics/rows.json')


class ParenthesizedTests(unittest.TestCase):
    def test_source_glyph_already_bound_elsewhere_is_not_duplicated(self):
        args = example()
        rows = json.loads(args[4].read_text(encoding='utf-8'))['rows']
        char = next(c for s in rows[0]['segments'] for c in s['characters'] if c['text'] == '呦')
        source_sha = hashlib.sha256((args[0] / 'source.png').read_bytes()).hexdigest()
        # Existing association protocol points this exact glyph at source243,
        # the following principal attack. The new stage must report conflict.
        payload = json.dumps([source_sha, rows[0]['row_id'], char['box'], 243, '1'], sort_keys=True)
        prior_id = 'source-page-lyric-' + hashlib.sha256(payload.encode()).hexdigest()[:20]
        root = E.parse(args[1]).getroot()
        node = root.findall('.//note')[7]
        for existing in node.findall('lyric'):
            if existing.get('number', '1') == '1':
                node.remove(existing)
        lyric = E.SubElement(node, 'lyric', {'id': prior_id, 'number': '1'})
        E.SubElement(lyric, 'text').text = '呦'
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / 'candidate.musicxml'
            E.ElementTree(root).write(file, encoding='utf-8', xml_declaration=True)
            result, audit = attach(args[0], file, *args[2:])
        self.assertNotIn(6, [a['ordinal'] for a in audit['additions']])
        self.assertTrue(any(r['reason'] == 'same_source_glyph_already_bound_to_different_attack' for r in audit['review']))

    def test_erasing_complete_brackets_withholds_only_affected_group(self):
        import cv2
        args = example()
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        gray[349:396, 866:884] = 255
        gray[349:396, 936:953] = 255
        root, audit = attach(*args, gray=gray)
        self.assertNotIn(6, [a['ordinal'] for a in audit['additions']])
        self.assertEqual([a['ordinal'] for a in audit['additions']], [19, 33])

    def test_erasing_actual_notehead_withholds_corresponding_syllable(self):
        import cv2
        args = example()
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        gray[239:263, 860:889] = 255
        root, audit = attach(*args, gray=gray)
        self.assertNotIn(6, [a['ordinal'] for a in audit['additions']])
        self.assertEqual([a['ordinal'] for a in audit['additions']], [19, 33])

    def test_erasing_actual_character_withholds_corresponding_syllable(self):
        import cv2
        args = example()
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        gray[354:391, 888:931] = 255
        root, audit = attach(*args, gray=gray)
        self.assertNotIn(6, [a['ordinal'] for a in audit['additions']])

    def test_second_application_is_exact_without_duplicate_text(self):
        args = example()
        first, initial = attach(*args)
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / 'candidate.musicxml'
            E.ElementTree(first).write(file, encoding='utf-8', xml_declaration=True)
            second, repeated = attach(args[0], file, *args[2:])
        self.assertEqual(repeated['additions'], [])
        self.assertEqual(E.tostring(first), E.tostring(second))

    def test_whole_group_finds_single_half_note_and_grace_decorated_principal(self):
        root, audit = attach(*example())
        notes = root.findall('.//note')
        for ordinal in [6, 19, 33]:
            self.assertIn('呦', [l.findtext('text') for l in notes[ordinal].findall('lyric')])
        self.assertFalse(any(n.findall('lyric') for n in [notes[17], notes[18]]))
        self.assertEqual([a['ordinal'] for a in audit['additions']], [6, 19, 33])
        self.assertTrue(audit['all_existing_music_context_and_lyrics_exact'])


if __name__ == '__main__':
    unittest.main()
