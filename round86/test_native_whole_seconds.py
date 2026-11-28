import sys
import unittest
import xml.etree.ElementTree as E
from pathlib import Path

import cv2

from native_whole_seconds import write_case

ROOT=Path(__file__).resolve().parents[1]
CASE=ROOT/'round73/copisteria-first-v1/jiewo/page-01'

class NativeWholeSecondsTests(unittest.TestCase):
    def test_native_writer_handles_source_proved_whole_second(self):
        result=write_case(CASE)
        root=E.fromstring(result['candidate_xml'])
        m=root.find("part[@id='P2']").findall('measure')[2]
        notes=[n for n in m.findall('note')if n.findtext('staff')=='2']
        self.assertEqual(len(notes),2)
        self.assertIsNotNone(notes[1].find('chord'))
        self.assertTrue(any(r['member_symbol']==5 and r['root_symbol']==62 for r in result['extended_attachments']))

    def test_erased_source_keeps_exact_native_baseline(self):
        gray=cv2.imread(str(CASE/'source.png'),0);gray[993:1017,1374:1406]=255
        result=write_case(CASE,gray)
        self.assertEqual(result['candidate_xml'],result['baseline_xml'])
        self.assertEqual(result['extended_attachments'],[])

    def test_new_three_image_cases_stay_unchanged(self):
        for name in ['clean-3-8','clean-2-4','book-photo']:
            case=ROOT/f'round83/copisteria-first-v1/{name}/page-01'
            result=write_case(case)
            self.assertEqual(result['candidate_xml'],result['baseline_xml'])

if __name__=='__main__':unittest.main()
