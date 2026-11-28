import unittest
from lyric_characters import characters


def row(text):
    return {'segments': [{'characters': [
        {'text': t, 'confidence': 1, 'box': [[i * 20, 0], [i * 20 + 18, 0],
                                          [i * 20 + 18, 20], [i * 20, 20]]}
        for i, t in enumerate(text)]}]}


class CharacterTests(unittest.TestCase):
    def test_compound_voice_labels_are_not_sung_syllables(self):
        for label in ['男中', '男齐', '女高独唱', '童声齐唱', '第二遍', '女男高', '女、男低']:
            self.assertEqual(''.join(c['text'] for c in characters(row('（' + label + '）亲人'))), '亲人')

    def test_parenthesized_sung_interjections_are_retained(self):
        self.assertEqual(''.join(c['text'] for c in characters(row('（呦）红军来'))), '呦红军来')


if __name__ == '__main__':
    unittest.main()
