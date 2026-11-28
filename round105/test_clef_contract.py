import unittest
from clef_contract import require_only_pitch_clef_delta

BEFORE='<score-partwise><part><measure><attributes><clef><sign>G</sign><line>2</line></clef></attributes><note><pitch><step>E</step><octave>4</octave></pitch><duration>4</duration><voice>1</voice><lyric><text>字</text></lyric></note></measure></part></score-partwise>'
AFTER=BEFORE.replace('<sign>G','<sign>F').replace('<line>2','<line>4').replace('<step>E','<step>G').replace('<octave>4','<octave>2')


class ClefContractTests(unittest.TestCase):
    def test_pitch_and_clef_delta_is_accepted(self):require_only_pitch_clef_delta(BEFORE,AFTER)

    def test_other_note_fields_and_key_time_changes_are_rejected(self):
        for changed in [AFTER.replace('<duration>4','<duration>3'),AFTER.replace('<voice>1','<voice>2'),
                        AFTER.replace('字','词'),AFTER.replace('<attributes>','<attributes><key><fifths>2</fifths></key>')]:
            with self.assertRaises(ValueError):require_only_pitch_clef_delta(BEFORE,changed)


if __name__=='__main__':unittest.main()
