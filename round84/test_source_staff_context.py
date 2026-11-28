"""Source-aligned delayed-part definitions must survive real MusicXML import."""
import sys
import copy
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import verovio
from music21 import converter

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round73'))
from copisteria_replay import reading
from source_staff_context import repair

NS={'m':'http://www.music-encoding.org/ns/mei'}

def actual():
    folder='chishui/page-04'
    source=ET.parse(ROOT/'round82/final-candidates-v1'/folder/'candidate.musicxml').getroot()
    return source,reading(ROOT/'round73/copisteria-first-v1'/folder)

class ContextTests(unittest.TestCase):
    def test_hidden_introduction_carries_meter_changes_and_real_entry_time(self):
        folder='chishui/page-01'
        source=ET.parse(ROOT/'round82/final-candidates-v1'/folder/'candidate.musicxml').getroot()
        root,changes=repair(source,reading(ROOT/'round73/copisteria-first-v1'/folder))
        score=converter.parseData(ET.tostring(root,encoding='unicode'),format='musicxml')
        vocal=next(p for p in score.parts if p.partName=='Part 1')
        self.assertEqual(vocal.measure(7).offset,22,
                         'The silent introduction changes from 4/4 to 2/4 before entry')

    def test_second_export_is_idempotent(self):
        source,rd=actual();first,changes=repair(source,rd)
        second,again=repair(first,rd)
        self.assertEqual(ET.tostring(first),ET.tostring(second))
        self.assertEqual(again,[])

    def test_source_system_breaks_bound_the_silent_opening(self):
        source,rd=actual();root,changes=repair(source,rd)
        ms=root.find("part[@id='P1']").findall('measure')
        self.assertEqual([i+1 for i,m in enumerate(ms)if m.find("print[@new-system='yes']")is not None],[5,9,13])

    def test_missing_actual_clef_glyph_cannot_seed_a_definition(self):
        source,rd=actual();copyrd=copy.deepcopy(rd)
        for symbol in copyrd.layout.syms:
            if symbol.staff==4 and copyrd.tok.get(symbol.i,{}).get('cls',{}).get('v')=='clef_F4':
                copyrd.tok[symbol.i]['real']['p']=0
        root,changes=repair(source,copyrd)
        self.assertEqual(changes,[])
        self.assertEqual(ET.tostring(root),ET.tostring(source))

    def test_delayed_bass_clef_exists_after_real_import(self):
        source,rd=actual();root,changes=repair(source,rd)
        tk=verovio.toolkit();tk.setOptions({'inputFrom':'musicxml'})
        self.assertTrue(tk.loadData(ET.tostring(root,encoding='unicode')))
        mei=ET.fromstring(tk.getMEI())
        staff=mei.find('.//m:staffDef[@n="2"]',NS)
        self.assertIsNotNone(staff)
        self.assertIsNotNone(staff.find('m:clef[@shape="F"][@line="4"]',NS),
                             'Real imported male staff has no bass-clef definition')

    def test_absent_source_staff_is_hidden_before_entry(self):
        source,rd=actual();root,changes=repair(source,rd)
        measures=root.find("part[@id='P2']").findall('measure')
        self.assertIsNotNone(measures[0].find("attributes/staff-details[@print-object='no']"))
        self.assertIsNotNone(measures[4].find("attributes/staff-details[@print-object='yes']"))
        self.assertTrue(all(m.find('note')is None for m in measures[:4]))
        self.assertTrue(all(m.find('forward/duration')is not None for m in measures[:4]))

    def test_all_existing_notes_and_lyrics_are_unchanged(self):
        source,rd=actual();root,changes=repair(source,rd)
        self.assertEqual([ET.tostring(n)for n in source.findall('.//note')],
                         [ET.tostring(n)for n in root.findall('.//note')])

if __name__=='__main__':unittest.main()
