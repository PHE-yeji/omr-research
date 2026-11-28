import copy
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as E
import cv2
from interval_lyrics import prepare_rows, attach, ROOT
from isolated_glyphs import load

def fixture():
    folder = ROOT/'round97/current-exports32-v1/jiewo/page-05'
    a = load(folder/'audit.json')
    evidence = ROOT/'round98/source-glyph-evidence32-v2/jiewo/page-05/evidence.json'
    return a, folder/'candidate.musicxml', evidence

def run(candidate=None,gray=None):
    a, original, evidence = fixture()
    with tempfile.TemporaryDirectory() as directory:
        rows = Path(directory)/'rows.json'
        rows.write_text(json.dumps(prepare_rows(a['case'],a['rows'],evidence,gray),ensure_ascii=False),encoding='utf-8')
        return attach(a['case'],candidate or original,Path(a['geometry_dir'])/'segmentation.json',
                      Path(a['geometry_dir'])/'systems.json',rows,gray=gray)

class IntervalLyricTests(unittest.TestCase):
    def test_proved_chars_attach_and_missing_head_evidence_remains_in_review(self):
        root, audit = run()
        target = [(x['text'],x['part'],x['voice'],x['verse'])for x in audit['additions']if x['source_row_id']==5]
        self.assertEqual(target,[('不',2,'1','1'),('啊',2,'1','1')])
        self.assertIn({'row_id':5,'text':'喻','reason':'new_post_insert_lyric_requires_actual_independent_head'},audit['review'])
        self.assertFalse(any(x['text']=='言' for x in audit['additions']if x['source_row_id']==5))

    def test_all_existing_music_and_lyrics_preserved(self):
        root, audit = run()
        ids = {a['id']for a in audit['additions']}
        for note in root.findall('.//note'):
            for lyric in note.findall('lyric'):
                if lyric.get('id')in ids:note.remove(lyric)
        self.assertEqual(E.tostring(root),E.tostring(E.parse(fixture()[1]).getroot()))

    def test_repeat_application_preserves_source_glyph_ids(self):
        root, audit = run()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'candidate.musicxml'
            E.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
            second, again = run(path)
        self.assertEqual(again['additions'],[])
        self.assertEqual(E.tostring(second),E.tostring(root))

    def test_prepared_score_tampering_is_rejected(self):
        a, candidate, evidence = fixture()
        rows = prepare_rows(a['case'],a['rows'],evidence)
        rows['rows'][5]['segments'][0]['characters'][0]['confidence'] = 1.0
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'rows.json'
            path.write_text(json.dumps(rows,ensure_ascii=False),encoding='utf-8')
            with self.assertRaisesRegex(AssertionError,'prepared source rows changed'):
                attach(a['case'],candidate,Path(a['geometry_dir'])/'segmentation.json',
                       Path(a['geometry_dir'])/'systems.json',path)

    def test_same_glyph_already_bound_elsewhere_is_not_duplicated(self):
        root, audit = run()
        item = next(a for a in audit['additions']if a['source_row_id']==5 and a['text']=='不')
        notes = root.findall('.//note')
        lyric = next(l for l in notes[item['ordinal']].findall('lyric')if l.get('id')==item['id'])
        notes[item['ordinal']].remove(lyric)
        notes[43].append(lyric)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'candidate.musicxml'
            E.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
            after, again = run(path)
        self.assertFalse(any(a['id']==item['id']for a in again['additions']))
        self.assertEqual(E.tostring(after),E.tostring(root))

if __name__ == '__main__':
    unittest.main()
