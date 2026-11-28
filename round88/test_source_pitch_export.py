"""Source geometry tests; references are evaluation-only and never inferred."""
import sys
import shutil
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round88'), str(ROOT / 'round87')]
from source_pitch_export import prepare
from source_pitch_export import propose


def musical_pitch(node):
    return (node.findtext('pitch/step'), int(node.findtext('pitch/alter', '0')),
            int(node.findtext('pitch/octave')))


class PitchExportTests(unittest.TestCase):
    def test_erasing_actual_bass_clef_withholds_bass_pitch_changes(self):
        import cv2
        case = ROOT / 'round73/copisteria-first-v1/jiewo/page-06'
        seg = ROOT / 'round72/homr-first-v1/jiewo/page-06/segmentation.json'
        gray = cv2.imread(str(case / 'source.png'), 0)
        gray[1350:1510, 240:345] = 255
        plan = propose(case, seg, gray)
        self.assertFalse(any(c['source_staff'] == 5 for c in plan['changes']))

    def test_erasing_actual_head_withholds_its_pitch_change(self):
        import cv2
        case = ROOT / 'round73/copisteria-first-v1/jiewo/page-04'
        seg = ROOT / 'round72/homr-first-v1/jiewo/page-04/segmentation.json'
        gray = cv2.imread(str(case / 'source.png'), 0)
        gray[1438:1460, 1702:1730] = 255
        plan = propose(case, seg, gray)
        self.assertFalse(any(c['symbol_index'] == 337 for c in plan['changes']))

    def test_relocated_unnamed_input_needs_no_historical_provenance_path(self):
        source = ROOT / 'round73/copisteria-first-v1/jiewo/page-04'
        seg = ROOT / 'round72/homr-first-v1/jiewo/page-04/segmentation.json'
        with tempfile.TemporaryDirectory() as temporary:
            case = Path(temporary) / 'unseen-directory-name'
            case.mkdir()
            for name in ['source.png', 'source.musicxml', 'layout.json', 'source.reading.json']:
                shutil.copyfile(source / name, case / name)
            plan = propose(case, seg)
        self.assertTrue(any(c['symbol_index'] == 337 for c in plan['changes']))
        self.assertFalse(plan['historical_provenance_or_candidate_read'])

    def test_source_supported_positions_replace_both_invalid_p4_octaves(self):
        case = ROOT / 'round73/copisteria-first-v1/jiewo/page-04'
        seg = ROOT / 'round72/homr-first-v1/jiewo/page-04/segmentation.json'
        root, audit = prepare(case, seg)
        notes = root.findall('.//note')
        self.assertEqual(musical_pitch(notes[151]), ('E', -1, 3))
        self.assertEqual(musical_pitch(notes[152]), ('A', -1, 3))
        self.assertTrue(audit['all_nonpitch_note_content_preserved'])

    def test_source_supported_positions_replace_all_invalid_p6_octaves(self):
        case = ROOT / 'round73/copisteria-first-v1/jiewo/page-06'
        seg = ROOT / 'round72/homr-first-v1/jiewo/page-06/segmentation.json'
        root, audit = prepare(case, seg)
        notes = root.findall('.//note')
        for ordinal, pitch in [(134, ('A', -1, 3)), (173, ('B', -1, 3)), (174, ('G', 0, 3))]:
            self.assertEqual(musical_pitch(notes[ordinal]), pitch)
        self.assertTrue(audit['all_nonpitch_note_content_preserved'])


if __name__ == '__main__':
    unittest.main()
