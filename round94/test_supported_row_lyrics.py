import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as E

import cv2

from supported_row_lyrics import attach, ROOT
from uncompressed_rows import sha


def example():
    p = ROOT / 'round93/current-exports32-v3/yingshanhong/page-02'
    audit = json.loads((p / 'audit.json').read_text(encoding='utf-8'))
    return (Path(audit['case']), p / 'candidate.musicxml',
            Path(audit['geometry_dir']) / 'segmentation.json',
            Path(audit['geometry_dir']) / 'systems.json', Path(audit['rows']))


def evidence():
    raw = ROOT / 'round92/uncompacted-source-characters-v3/yingshanhong-p2-r0.json'
    return {'source_rows_sha256': sha(example()[4]),
            'rows': [{'row_id': 0, 'raw': str(raw), 'raw_sha256': sha(raw)}]}


class SupplementalTests(unittest.TestCase):
    def test_original_full_row_support_recovers_missing_character(self):
        after, audit = attach(*example(), evidence())
        added = [a for a in audit['additions'] if a['text'].startswith('来')]
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0]['ocr_score'], .65339)
        self.assertEqual(added[0]['uncompressed_visual_support']['uncompressed_ocr_score'], .95822)

    def test_without_original_row_evidence_no_new_lyrics(self):
        args = example()
        before = E.parse(args[1]).getroot()
        after, audit = attach(*args, {'source_rows_sha256': sha(args[4]), 'rows': []})
        self.assertEqual(audit['additions'], [])
        self.assertEqual(E.tostring(before), E.tostring(after))

    def test_erased_original_glyph_withholds_new_lyric(self):
        args = example()
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        gray[352:395, 1849:1878] = 255
        after, audit = attach(*args, evidence(), gray=gray)
        self.assertEqual(audit['additions'], [])

    def test_existing_music_and_lyrics_remain_exact(self):
        args = example()
        before = E.parse(args[1]).getroot()
        after, audit = attach(*args, evidence())
        ids = {a['id'] for a in audit['additions']}
        for n in after.findall('.//note'):
            for l in n.findall('lyric'):
                if l.get('id') in ids:
                    n.remove(l)
        self.assertEqual(E.tostring(before), E.tostring(after))

    def test_second_application_does_not_duplicate(self):
        args = example()
        first, audit = attach(*args, evidence())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.musicxml'
            E.ElementTree(first).write(path, encoding='utf-8', xml_declaration=True)
            second, audit = attach(args[0], path, *args[2:], evidence())
        self.assertEqual(audit['additions'], [])
        self.assertEqual(E.tostring(first), E.tostring(second))

    def test_missing_actual_notehead_withholds_supplement(self):
        args = example()
        gray = cv2.imread(str(args[0] / 'source.png'), 0)
        gray[222:245, 1851:1876] = 255
        after, audit = attach(*args, evidence(), gray=gray)
        self.assertEqual(audit['additions'], [])

    def test_original_glyph_bound_to_other_attack_is_not_duplicated(self):
        args = example()
        root = E.parse(args[1]).getroot()
        payload = json.dumps([sha(args[0] / 'source.png'), 0,
                              [[1849, 354], [1878, 354], [1878, 392], [1849, 392]],
                              19, '1'], sort_keys=True)
        identifier = 'source-page-lyric-' + hashlib.sha256(payload.encode()).hexdigest()[:20]
        # Preserve this intentionally conflicting prior association as evidence.
        lyric = E.SubElement(root.findall('.//note')[6], 'lyric', {'id': identifier, 'number': '1'})
        E.SubElement(lyric, 'text').text = '来，'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.musicxml'
            E.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)
            after, audit = attach(args[0], path, *args[2:], evidence())
        self.assertEqual(audit['additions'], [])
        self.assertTrue(any(r['reason'] == 'same_source_glyph_already_bound_to_different_attack'
                            for r in audit['review']))

    def test_existing_target_lyric_is_preserved_as_conflict(self):
        args = example()
        root = E.parse(args[1]).getroot()
        lyric = E.SubElement(root.findall('.//note')[10], 'lyric', {'number': '1'})
        E.SubElement(lyric, 'text').text = '保留'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.musicxml'
            E.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)
            try:
                after, audit = attach(args[0], path, *args[2:], evidence())
            except AssertionError:
                self.fail('A target lyric conflict must be reported without aborting the page')
        self.assertEqual(audit['additions'], [])
        self.assertEqual(after.findall('.//note')[10].findtext('lyric/text'), '保留')

    def test_supplement_with_unchanged_glyph_scope_still_requires_actual_head(self):
        path = ROOT / 'round93/current-exports32-v3/yingshanhong/page-06'
        audit = json.loads((path / 'audit.json').read_text(encoding='utf-8'))
        ev = json.loads((ROOT / 'round94/fresh-row-evidence32-v2/yingshanhong/page-06/evidence.json').read_text(encoding='utf-8'))
        gray = cv2.imread(str(Path(audit['case']) / 'source.png'), 0)
        gray[262:284, 882:908] = 255
        after, result = attach(audit['case'], audit['candidate'],
            Path(audit['geometry_dir']) / 'segmentation.json',
            Path(audit['geometry_dir']) / 'systems.json', audit['rows'], ev, gray=gray)
        self.assertEqual(result['additions'], [])


if __name__ == '__main__':
    unittest.main()
