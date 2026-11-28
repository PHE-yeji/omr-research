"""Contracts for the real pinned-model advisory experiment, without mocks."""
import unittest
from pathlib import Path

from probe_context import Context


class ContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = Context(Path(__file__).resolve().parent / 'bert-base-chinese')

    def test_unrepresented_source_character_keeps_an_unscorable_record(self):
        try:
            result = self.model.score('纸上写着鿽这个字。', 4, ['鿽', '米'])
        except AssertionError:
            self.fail('A source character outside the model vocabulary aborts the entire cohort')
        self.assertEqual(result['unscorable_candidates'], ['鿽'])
        self.assertIsNone(result['preferred_existing_candidate'])
        self.assertFalse(result['automatic_source_edit'])

    def test_a_more_likely_word_cannot_introduce_an_unobserved_candidate(self):
        result = self.model.score('妈妈请你快回米。', 6, ['米'])
        self.assertEqual(set(result['candidate_log_probabilities']), {'米'})
        self.assertEqual(result['preferred_existing_candidate'], '米')
        self.assertFalse(result['automatic_source_edit'])

    def test_identical_masked_context_does_not_reveal_the_written_name(self):
        first = self.model.score('他的名字叫李米。', 6, ['米', '来'])
        second = self.model.score('他的名字叫李来。', 6, ['来', '米'])
        self.assertEqual(first['candidate_log_probabilities'], second['candidate_log_probabilities'])
        self.assertEqual(first['preferred_existing_candidate'], second['preferred_existing_candidate'])


if __name__ == '__main__':
    unittest.main()
