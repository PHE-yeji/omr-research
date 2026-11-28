import copy
import sys
import unittest
import xml.etree.ElementTree as E
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round82'))
from current_source_ownership import provenance
from source_whole_seconds import plan
from native_whole_seconds import write_case
from checked_whole_transfer import repair

class CheckedTransferTests(unittest.TestCase):
    def test_target_key_conflict_rejects_new_pitch(self):
        case=ROOT/'round73/copisteria-first-v1/jiewo/page-07'
        root=E.parse(ROOT/'round85/final-candidates-v2/jiewo/page-07/candidate.musicxml').getroot()
        root.find('part/measure/attributes/key/fifths').text='0'
        result,changes=repair(root,provenance('jiewo/page-07'),plan(case),write_case(case))
        self.assertEqual(changes,[])
        self.assertEqual(E.tostring(root),E.tostring(result))

if __name__=='__main__':unittest.main()
