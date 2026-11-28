import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as E
from whole_export import prepare
from native_music import ROOT
import json
import cv2

def example():
    folder=ROOT/'round98/current-exports32-v2/jiewo/page-05/score'
    audit=json.loads((folder/'audit.json').read_text(encoding='utf-8'))
    return Path(audit['case']),folder/'candidate.musicxml',Path(audit['geometry_dir'])/'segmentation.json'

class WholeExportTests(unittest.TestCase):
    def test_two_complete_source_whole_dyads_keep_older_notes_and_restore_members(self):
        root,audit=prepare(*example())
        part=root.findall('part')[1]
        for measure in part.findall('measure')[6:8]:
            notes=[n for n in measure.findall('note')if n.find('pitch')is not None]
            self.assertEqual([(n.findtext('pitch/step'),n.findtext('pitch/alter'),n.findtext('type'),n.find('chord')is not None)for n in notes],
                             [('C','-1','whole',False),('D','-1','whole',True)])
        self.assertEqual(len(audit['new_notes']),2)

    def test_old_lyrics_remain_exact_even_after_ordinal_insertions(self):
        args=example();root,audit=prepare(*args)
        old=E.parse(args[1]).getroot()
        self.assertEqual([E.tostring(n)for n in root.findall('.//lyric')],
                         [E.tostring(n)for n in old.findall('.//lyric')])

    def test_repeated_source_application_is_idempotent(self):
        args=example();root,audit=prepare(*args)
        with tempfile.TemporaryDirectory()as directory:
            path=Path(directory)/'candidate.musicxml';E.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
            after,again=prepare(args[0],path,args[2])
        self.assertEqual(E.tostring(after),E.tostring(root))
        self.assertEqual(again['new_notes'],[])

    def test_changed_prior_clock_is_rejected(self):
        args=example();root=E.parse(args[1]).getroot()
        root.findall('part')[1].findall('measure')[6].find('note/duration').text='47'
        with tempfile.TemporaryDirectory()as directory:
            path=Path(directory)/'candidate.musicxml';E.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
            with self.assertRaises(AssertionError):prepare(args[0],path,args[2])

    def test_altered_restored_clock_is_rejected_on_repeated_application(self):
        args=example();root,audit=prepare(*args)
        root.findall('part')[1].findall('measure')[6].find('note/duration').text='47'
        with tempfile.TemporaryDirectory()as directory:
            path=Path(directory)/'candidate.musicxml';E.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
            with self.assertRaises(AssertionError):prepare(args[0],path,args[2])

    def test_changed_new_member_pitch_is_rejected_on_repeated_application(self):
        args=example();root,audit=prepare(*args)
        root.findall('.//note')[audit['new_notes'][0]['ordinal']].find('pitch/step').text='F'
        with tempfile.TemporaryDirectory()as directory:
            path=Path(directory)/'candidate.musicxml';E.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
            with self.assertRaises(AssertionError):prepare(args[0],path,args[2])

if __name__=='__main__':
    unittest.main()
