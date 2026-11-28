import copy
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as E

from source_text_dynamics import prepare

ROOT=Path(__file__).resolve().parents[1]

def example(page=2):
    folder=ROOT/'round100/first-pass-v1'/f'page-{page:02}'/'export'
    audit=json.loads((folder/'audit.json').read_text(encoding='utf8'))
    return Path(audit['case']),folder/'candidate.musicxml',Path(audit['rows']),audit['combined_native_owners']

def dynamics(root,part):
    return [d.tag for d in root.findall('part')[part-1].findall('.//dynamics/*')]

class SourceTextDynamicsTests(unittest.TestCase):
    def test_cjk_glyphs_do_not_emit_ten_false_vocal_dynamics(self):
        root,audit=prepare(*example())
        self.assertEqual(dynamics(root,1),[])
        self.assertEqual(len(audit['removed_dynamics']),10)

    def test_actual_piano_fp_survives_next_to_vocal_text(self):
        root,audit=prepare(*example())
        self.assertEqual(dynamics(root,2),['fp'])

    def test_notes_and_lyrics_are_not_rewritten(self):
        args=example();before=E.parse(args[1]).getroot();root,audit=prepare(*args)
        self.assertEqual([E.tostring(n) for n in before.findall('.//note')],
                         [E.tostring(n) for n in root.findall('.//note')])

    def test_missing_second_ocr_view_keeps_ambiguous_music(self):
        args=list(example());data=json.loads(args[2].read_text(encoding='utf8'))
        for row in data['rows']:row.pop('server_view',None)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'rows.json';path.write_text(json.dumps(data),encoding='utf8');args[2]=path
            root,audit=prepare(*args)
        self.assertEqual(len(dynamics(root,1)),10)
        self.assertEqual(audit['removed_dynamics'],[])

    def test_unbound_ocr_text_cannot_delete_music(self):
        args=list(example());data=json.loads(args[2].read_text(encoding='utf8'))
        for row in data['rows']:
            for segment in row['segments']:
                for char in segment['characters']:char['text']='字'
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'rows.json';path.write_text(json.dumps(data),encoding='utf8');args[2]=path
            root,audit=prepare(*args)
        self.assertEqual(len(dynamics(root,1)),10)
        self.assertEqual(audit['removed_dynamics'],[])

    def test_mismatched_source_pixels_are_rejected(self):
        args=list(example());data=json.loads(args[2].read_text(encoding='utf8'))
        data['source']['sha256']='0'*64
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'rows.json';path.write_text(json.dumps(data),encoding='utf8');args[2]=path
            with self.assertRaises(AssertionError):prepare(*args)

    def test_repeated_application_is_identical(self):
        args=list(example());root,audit=prepare(*args)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'candidate.musicxml';E.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True);args[1]=path
            again,second=prepare(*args)
        self.assertEqual(E.tostring(root),E.tostring(again))
        self.assertEqual(second['removed_dynamics'],[])

    def test_deleting_real_dynamic_is_detected(self):
        args=list(example());root=E.parse(args[1]).getroot()
        for m in root.findall('part')[1].findall('measure'):
            for d in list(m.findall('direction')):
                if d.find('direction-type/dynamics') is not None:m.remove(d)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'candidate.musicxml';E.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True);args[1]=path
            with self.assertRaises(AssertionError):prepare(*args)

if __name__=='__main__':unittest.main()
