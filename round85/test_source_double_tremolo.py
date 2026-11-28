import base64
import io
import json
import sys
import unittest
import xml.etree.ElementTree as E
from pathlib import Path

import cv2
import mido
import verovio

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round82'))
from current_source_ownership import provenance
from source_double_tremolo import plan,repair

CASE=ROOT/'round73/copisteria-first-v1/chishui/page-01'

class TremoloTests(unittest.TestCase):
    def test_second_supported_source_handles_native_duration_clipping(self):
        case=ROOT/'round73/copisteria-first-v1/yingshanhong/page-01'
        proposals=plan(case)
        self.assertEqual([p['source_symbols']for p in proposals],[[150,163],[243,246]])
        source=E.parse(ROOT/'round84/final-candidates-v3/yingshanhong/page-01/candidate.musicxml').getroot()
        root,changes=repair(source,provenance('yingshanhong/page-01'),proposals)
        self.assertEqual(len(changes),2)
        self.assertEqual([c['measure']for c in changes],[9,12])
        self.assertEqual([E.tostring(n)for n in source.findall('.//pitch')],[E.tostring(n)for n in root.findall('.//pitch')])
        for change in changes:
            m=root.findall('part')[change['part']-1].findall('measure')[change['measure']-1]
            notes=[n for n in m.findall('note')if n.find('notations/ornaments/tremolo')is not None]
            self.assertEqual([(n.findtext('type'),n.findtext('duration'))for n in notes],[('half','24')]*2)

    def test_recovery_is_idempotent(self):
        source=E.parse(ROOT/'round84/final-candidates-v3/chishui/page-01/candidate.musicxml').getroot()
        owners=provenance('chishui/page-01');proposals=plan(CASE)
        first,changes=repair(source,owners,proposals);second,again=repair(first,owners,proposals)
        self.assertEqual(E.tostring(first),E.tostring(second));self.assertEqual(again,[])

    def test_breaking_full_floating_rails_rejects_recovery(self):
        gray=cv2.imread(str(CASE/'source.png'),0)
        gray[1460:1535,470:505]=255
        self.assertFalse(any(p['source_symbols']==[230,93]for p in plan(CASE,gray)))

    def test_actual_three_floating_strokes_recover_double_tremolo(self):
        proposals=plan(CASE)
        selected=[p for p in proposals if p['source_symbols']==[230,93]]
        self.assertEqual(len(selected),1)
        self.assertEqual(selected[0]['strokes'],3)

    def test_erasing_actual_beams_rejects_recovery(self):
        gray=cv2.imread(str(CASE/'source.png'),0)
        gray[1460:1535,410:578]=255
        self.assertFalse(any(p['source_symbols']==[230,93]for p in plan(CASE,gray)))

    def test_filling_actual_hollow_bodies_rejects_recovery(self):
        gray=cv2.imread(str(CASE/'source.png'),0)
        cv2.ellipse(gray,(337,1619),(12,8),-20,0,360,0,-1)
        cv2.ellipse(gray,(627,1553),(12,8),-20,0,360,0,-1)
        self.assertFalse(any(p['source_symbols']==[230,93]for p in plan(CASE,gray)))

    def test_real_xml_import_midi_does_not_stretch_tremolo_bar(self):
        source=E.parse(ROOT/'round84/final-candidates-v3/chishui/page-01/candidate.musicxml').getroot()
        root,changes=repair(source,provenance('chishui/page-01'),plan(CASE))
        self.assertEqual(len(changes),1)
        tremolos=root.findall('.//tremolo')
        self.assertEqual([(t.get('type'),t.text)for t in tremolos],[('start','3'),('stop','3')])
        self.assertEqual(len(root.findall('.//pitch')),len(source.findall('.//pitch')))
        tk=verovio.toolkit();tk.setOptions({'inputFrom':'musicxml'})
        self.assertTrue(tk.loadData(E.tostring(root,encoding='unicode')))
        midi=mido.MidiFile(file=io.BytesIO(base64.b64decode(tk.renderToMIDI())))
        track=next(t for t in midi.tracks if any(e.type=='track_name'and e.name=='Part 1'for e in t))
        now=0
        for e in track:
            now+=e.time
            if e.type=='note_on'and e.velocity:
                self.assertEqual(now/midi.ticks_per_beat,22)
                break
        else:self.fail('No actual voice entry in MIDI')

if __name__=='__main__':unittest.main()
