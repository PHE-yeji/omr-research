"""Previously seen source controls for reusable lyric association."""
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round89'))
from source_lyrics import attach


def example(work, page):
    folder = f'{work}/page-{page:02}'
    return (ROOT / 'round73/copisteria-first-v1' / folder,
            ROOT / 'round88/replay32-v1' / folder / 'candidate.musicxml',
            ROOT / 'round72/homr-first-v1' / folder / 'segmentation.json',
            ROOT / 'round72/homr-first-v1' / folder / 'systems.json',
            ROOT / 'round78/tight-rows-v2' / folder / 'rows.json')


class LyricTests(unittest.TestCase):
    def test_second_application_keeps_existing_lyrics_exact_without_duplicates(self):
        args = example('chishui', 4)
        first, audit = attach(*args)
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / 'candidate.musicxml'
            E.ElementTree(first).write(file, encoding='utf-8', xml_declaration=True)
            second, repeated = attach(args[0], file, *args[2:])
        self.assertEqual(repeated['additions'], [])
        self.assertEqual(E.tostring(first), E.tostring(second))

    def test_erasing_source_text_withholds_all_lyric_additions(self):
        import cv2
        import numpy as np
        args = example('taohua', 1)
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        root, audit = attach(*args, gray=np.full_like(gray, 255))
        self.assertEqual(audit['additions'], [])
        self.assertEqual(root.findall('.//lyric'), [])

    def test_two_printed_verses_stay_separate_on_same_source_staff(self):
        root, audit = attach(*example('taohua', 1))
        rows = [a for a in audit['additions'] if a['source_staff'] == 2]
        first = ''.join(a['text'] for a in rows if a['verse'] == '1')
        second = ''.join(a['text'] for a in rows if a['verse'] == '2')
        self.assertTrue(first.startswith('正月阳雀飞上'))
        self.assertTrue(second.startswith('四月花开百样红'))
        self.assertFalse(any(a['text'] in ['音乐知识宝', '关二'] for a in audit['additions']))

    def test_bass_row_keeps_bass_voice_and_excludes_performer_label(self):
        root, audit = attach(*example('chishui', 4))
        bass = [a for a in audit['additions'] if a['source_staff'] == 4]
        self.assertTrue(bass)
        self.assertTrue(all(a['part'] == 2 for a in bass))
        self.assertFalse(any(a['text'] in ['男', '女'] for a in audit['additions']))
        self.assertEqual(''.join(a['text'] for a in bass)[:2], '亲人')
        self.assertTrue(audit['all_existing_music_and_context_exact'])


if __name__ == '__main__':
    unittest.main()
