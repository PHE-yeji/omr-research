import sys
import unittest
import xml.etree.ElementTree as E
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
from current_source_ownership86 import provenance

class CurrentOwnershipTests(unittest.TestCase):
    def test_restored_member_keeps_native_identity_and_all_existing_note_owners(self):
        import current_source_ownership86 as current
        folder='jiewo/page-07'
        old=current.base.provenance(folder);new=provenance(folder)
        notes=E.parse(ROOT/'round86/final-candidates-v2'/folder/'candidate.musicxml').getroot().findall('.//note')
        self.assertEqual(len(new),len(notes))
        inserted=[(i,r)for i,r in enumerate(new)if r['proof']and r['proof']['symbol_index']==102 and r['proof']['source_staff_index']==6]
        self.assertEqual(len(inserted),1)
        at,owner=inserted[0]
        self.assertEqual(owner['part'],1);self.assertEqual(owner['measure'],5)
        existing=[dict(r,note_ordinal_with_rests=i)for i,r in enumerate(new[:at]+new[at+1:])]
        self.assertEqual(existing,old)

if __name__=='__main__':unittest.main()
