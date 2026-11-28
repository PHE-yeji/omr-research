"""Actual MIDI failures must remain visible in a complete diagnostic result."""
from fractions import Fraction as F
import unittest
import json
from pathlib import Path
import tempfile

from evaluate_midi_groups import check,inspect_controls


class MidiInspectionTests(unittest.TestCase):
    def fixture(self):
        controls=[dict(id='a',pitch='C4',source_onset='1/2',source_duration='1/6',
                       anchor_id='a',anchor_source_onset='1/2'),
                  dict(id='b',pitch='D4',source_onset='2/3',source_duration='1/6',
                       anchor_id='a',anchor_source_onset='1/2')]
        values={'a':dict(pitch=60,time=250),'b':dict(pitch=62,time=333)}
        notes=[dict(track=1,pitch=60,start=F(1,2),duration=F(19,120),time_ms=250),
               dict(track=1,pitch=62,start=F(2,3),duration=F(19,120),time_ms=1000/3)]
        return controls,values,notes

    def test_unique_attacks_with_one_tick_shortening_pass(self):
        controls,values,notes=self.fixture()
        inspect_controls(controls,values,notes,120)
        self.assertTrue(all(c['midi_match_unique']and c['relative_onset_pass']and c['duration_pass']for c in controls))

    def test_two_tick_shortening_is_reported_and_strict_mode_rejects(self):
        controls,values,notes=self.fixture();notes[1]['duration']=F(18,120)
        inspect_controls(controls,values,notes,120,collect_failures=True)
        self.assertTrue(controls[1]['relative_onset_pass'])
        self.assertFalse(controls[1]['duration_pass'])
        self.assertEqual(controls[1]['duration_error_ticks'],'-2')
        with self.assertRaises(AssertionError):inspect_controls(controls,values,notes,120)

    def test_ambiguous_anchor_is_never_selected_by_expected_duration(self):
        controls,values,notes=self.fixture()
        notes.append(dict(track=1,pitch=60,start=F(1,2),duration=F(29,120),time_ms=250))
        inspect_controls(controls,values,notes,120,collect_failures=True)
        self.assertFalse(controls[0]['midi_match_unique'])
        self.assertEqual(len(controls[0]['midi_candidates']),2)
        self.assertFalse(controls[1]['relative_onset_pass'])
        self.assertTrue(controls[1]['duration_pass'])
        with self.assertRaises(AssertionError):inspect_controls(controls,values,notes,120)

    def test_incomplete_reference_cannot_silently_skip_selected_groups(self):
        with tempfile.TemporaryDirectory()as d:
            candidate=Path(d)/'candidate.musicxml'
            candidate.write_text('<score-partwise><part><measure/></part></score-partwise>',encoding='utf8')
            candidate.with_name('audit.json').write_text(json.dumps(dict(source_timing_plan=dict(
                proposals=[dict(part=1,measure=1,attacks=[[0],[1],[2]])]))),encoding='utf8')
            reference=dict(part=1,local_measures=[],source_global_measures=[],measures={})
            with self.assertRaisesRegex(ValueError,'every selected'):
                check(candidate,reference,collect_failures=True)


if __name__=='__main__':unittest.main()
