import sys
import io
import base64
import unittest
import xml.etree.ElementTree as E
from pathlib import Path

import verovio
import mido
from fractions import Fraction as F

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round73'),str(ROOT/'round84')]
from copisteria_replay import reading
from source_staff_context import repair
from render_staff_visibility import carry_visibility

NS={'m':'http://www.music-encoding.org/ns/mei'}

class VisibilityTests(unittest.TestCase):
    def test_hidden_forward_keeps_exact_duration_in_actual_midi(self):
        folder='chishui/page-01'
        path=ROOT/'round82/final-candidates-v1'/folder/'candidate.musicxml'
        xml,changes=repair(E.parse(path).getroot(),reading(ROOT/'round73/copisteria-first-v1'/folder))
        tk=verovio.toolkit();tk.setOptions({'inputFrom':'musicxml'})
        self.assertTrue(tk.loadData(E.tostring(xml,encoding='unicode')))
        fixed,audit=carry_visibility(xml,E.fromstring(tk.getMEI()))
        E.register_namespace('',NS['m']);tk.setOptions({'inputFrom':'mei'})
        self.assertTrue(tk.loadData(E.tostring(fixed,encoding='unicode')))
        midi=mido.MidiFile(file=io.BytesIO(base64.b64decode(tk.renderToMIDI())))
        track=next(t for t in midi.tracks if any(e.type=='track_name'and e.name=='Part 1'for e in t))
        at=0;first=None
        for e in track:
            at+=e.time
            if e.type=='note_on'and e.velocity:first=F(at,midi.ticks_per_beat);break
        self.assertEqual(first,F(22),'Forward duration was replaced by a default full-bar mSpace')

    def test_declared_hidden_prefix_survives_actual_import(self):
        path=ROOT/'round82/final-candidates-v1/chishui/page-04/candidate.musicxml'
        xml,changes=repair(E.parse(path).getroot(),reading(ROOT/'round73/copisteria-first-v1/chishui/page-04'))
        tk=verovio.toolkit();tk.setOptions({'inputFrom':'musicxml','breaks':'encoded'})
        self.assertTrue(tk.loadData(E.tostring(xml,encoding='unicode')))
        original=E.fromstring(tk.getMEI());fixed,audit=carry_visibility(xml,original)
        measures=fixed.findall('.//m:measure',NS)
        self.assertEqual([m.find('m:staff[@n="2"]',NS).get('visible')for m in measures[:5]],['false']*4+['true'])
        self.assertEqual([E.tostring(n)for n in original.findall('.//m:note',NS)],
                         [E.tostring(n)for n in fixed.findall('.//m:note',NS)])

if __name__=='__main__':unittest.main()
