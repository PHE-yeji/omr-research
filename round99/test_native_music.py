import unittest
from xml.etree import ElementTree as E
from native_music import write_case
from test_source_whole_flags import example

class WholeNativeTests(unittest.TestCase):
    def test_original_writer_emits_both_wholes_as_one_attack_before_clipping(self):
        case,seg,gray=example()
        result=write_case(case,seg,gray)
        selected=[r for r in result['native_notes']if r['source_proof']and r['source_proof']['source_staff']==7
                  and r['source_proof']['symbol_index']in [103,55]]
        self.assertEqual([r['source_proof']['symbol_index']for r in selected],[103,55])
        notes=[E.fromstring(r['xml'])for r in selected]
        self.assertEqual([(n.findtext('pitch/step'),n.findtext('pitch/alter'),n.findtext('pitch/octave'),
                           n.findtext('type'),n.find('chord')is not None)for n in notes],
                         [('C','-1','4','whole',False),('D','-1','4','whole',True)])
        self.assertEqual(notes[0].findtext('duration'),notes[1].findtext('duration'))

    def test_erasing_missing_whole_preserves_previous_writer(self):
        case,seg,gray=example()
        gray[2305:2330,918:942]=255
        result=write_case(case,seg,gray)
        selected=[r for r in result['native_notes']if r['source_proof']and r['source_proof']['source_staff']==7
                  and r['source_proof']['symbol_index']==55]
        self.assertEqual(selected,[])

if __name__=='__main__':
    unittest.main()
