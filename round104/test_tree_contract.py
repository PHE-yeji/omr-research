import unittest
from tree_contract import require_only_curve_delta

BEFORE = '<score-partwise><part><measure><note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><tie type="start"/><notations><tied type="start"/></notations><lyric><text>字</text></lyric></note></measure></part></score-partwise>'
AFTER = BEFORE.replace('<tie type="start"/>', '').replace('<tied type="start"/>', '<slur type="start"/>')


class TreeContractTests(unittest.TestCase):
    def test_tie_to_slur_delta_is_accepted(self):
        require_only_curve_delta(BEFORE, AFTER)

    def test_pitch_rhythm_lyric_and_clef_changes_are_rejected(self):
        for changed in [AFTER.replace('<step>C', '<step>D'),
                        AFTER.replace('<duration>4', '<duration>3'),
                        AFTER.replace('字', '词'),
                        AFTER.replace('<measure>', '<measure><attributes><clef><sign>F</sign></clef></attributes>')]:
            with self.assertRaises(ValueError): require_only_curve_delta(BEFORE, changed)


if __name__ == '__main__':
    unittest.main()
