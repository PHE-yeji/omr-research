import json
import sys
import unittest
import xml.etree.ElementTree as E
from pathlib import Path

import cv2
import verovio

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round82')]
from current_source_ownership import provenance
from source_whole_seconds import plan,repair

CASE=ROOT/'round73/copisteria-first-v1/jiewo/page-01'
XML=ROOT/'round85/final-candidates-v2/jiewo/page-01/candidate.musicxml'
NS={'m':'http://www.music-encoding.org/ns/mei'}

class WholeSecondsTests(unittest.TestCase):
    def test_clipped_native_member_is_restored_from_actual_source(self):
        from native_whole_seconds import write_case
        case=ROOT/'round73/copisteria-first-v1/jiewo/page-07'
        original=E.parse(ROOT/'round85/final-candidates-v2/jiewo/page-07/candidate.musicxml').getroot()
        native=write_case(case)
        root,changes=repair(original,provenance('jiewo/page-07'),plan(case),native)
        self.assertEqual(len(changes),1)
        oldm=original.findall('part')[0].findall('measure')[4]
        newm=root.findall('part')[0].findall('measure')[4]
        self.assertEqual(len(newm.findall('note')),len(oldm.findall('note'))+1)
        self.assertEqual(newm.findall('note')[1].findtext('pitch/step'),'E')
        self.assertEqual(newm.findall('note')[1].findtext('pitch/alter'),'-1')
        self.assertIsNotNone(newm.findall('note')[1].find('chord'))
        self.assertEqual([E.tostring(l)for l in original.findall('.//lyric')],[E.tostring(l)for l in root.findall('.//lyric')])

    def test_idempotent_existing_chord_is_not_rewritten(self):
        original=E.parse(XML).getroot();owners=provenance('jiewo/page-01');proposals=plan(CASE)
        first,changes=repair(original,owners,proposals);second,again=repair(first,owners,proposals)
        self.assertEqual(E.tostring(first),E.tostring(second));self.assertEqual(again,[])

    def test_fill_source_hollow_ring_prevents_repair(self):
        gray=cv2.imread(str(CASE/'source.png'),0)
        cv2.ellipse(gray,(1389,1005),(13,8),10,0,360,0,-1)
        self.assertFalse(any(p['member_symbol']==5 and p['root_symbol']==62 for p in plan(CASE,gray)))

    def test_actual_attached_stem_prevents_stemless_whole_rule(self):
        gray=cv2.imread(str(CASE/'source.png'),0)
        cv2.line(gray,(1402,1005),(1402,940),0,2)
        self.assertFalse(any(p['member_symbol']==5 and p['root_symbol']==62 for p in plan(CASE,gray)))

    def test_source_whole_second_survives_member_radius(self):
        proposals=plan(CASE)
        self.assertEqual(len([p for p in proposals if p['root_symbol']==62 and p['member_symbol']==5]),1)

    def test_actual_import_contains_one_whole_chord_instead_of_two_sequential_notes(self):
        original=E.parse(XML).getroot();root,changes=repair(original,provenance('jiewo/page-01'),plan(CASE))
        self.assertEqual(len(changes),1)
        tk=verovio.toolkit();tk.setOptions({'inputFrom':'musicxml'})
        self.assertTrue(tk.loadData(E.tostring(root,encoding='unicode')))
        mei=E.fromstring(tk.getMEI());measure=mei.findall('.//m:measure',NS)[2]
        chords=measure.find('m:staff[@n="3"]',NS).findall('.//m:chord',NS)
        self.assertEqual(len(chords),1)
        self.assertEqual(len(chords[0].findall('m:note',NS)),2)
        self.assertEqual(chords[0].get('dur'),'1')
        self.assertEqual([E.tostring(n)for n in original.findall('.//pitch')],[E.tostring(n)for n in root.findall('.//pitch')])

    def test_erase_source_member_body_prevents_repair(self):
        gray=cv2.imread(str(CASE/'source.png'),0);gray[993:1017,1374:1406]=255
        self.assertFalse(any(p['member_symbol']==5 and p['root_symbol']==62 for p in plan(CASE,gray)))

if __name__=='__main__':unittest.main()
