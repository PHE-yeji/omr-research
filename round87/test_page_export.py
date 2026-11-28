import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as E

import verovio

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round87'))
from page_export import prepare

NS = {'m': 'http://www.music-encoding.org/ns/mei'}


class ExportTests(unittest.TestCase):
    def test_raw_delayed_bass_survives_actual_export_and_import(self):
        case = ROOT / 'round73/copisteria-first-v1/chishui/page-04'
        root, native, changes = prepare(case)
        tk = verovio.toolkit()
        tk.setOptions({'inputFrom': 'musicxml'})
        self.assertTrue(tk.loadData(E.tostring(root, encoding='unicode')))
        mei = E.fromstring(tk.getMEI())
        staff = mei.find('.//m:staffDef[@n="2"]', NS)
        self.assertIsNotNone(staff.find('m:clef[@shape="F"][@line="4"]', NS))
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]['first_source_measure'], 5)
        before = E.fromstring(native['candidate_xml'])
        self.assertEqual([E.tostring(n) for n in before.findall('.//note')],
                         [E.tostring(n) for n in root.findall('.//note')])

    def test_existing_context_keeps_native_tree_when_no_context_change(self):
        case = ROOT / 'round73/copisteria-first-v1/jiewo/page-07'
        root, native, changes = prepare(case)
        self.assertEqual(changes, [])
        self.assertEqual(E.tostring(root), E.tostring(E.fromstring(native['candidate_xml'])))


if __name__ == '__main__':
    unittest.main()
