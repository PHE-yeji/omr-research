from pathlib import Path
import tempfile
import unittest
from revise_case import revise,load
import cv2
from clef_evidence import collect
from clef_state import revise_context

ROOT=Path(__file__).resolve().parents[1]


class ClefRevisionTests(unittest.TestCase):
    def test_opening_and_next_bar_carry_are_both_repaired(self):
        geometry=load(ROOT/'round103/source-gated-cases-v1/page-03/recovery-audit.json')['geometry_dir']
        with tempfile.TemporaryDirectory()as tmp:
            result=revise(ROOT/'round104/revised-six-v1/page-03',geometry,Path(tmp)/'new')
            self.assertEqual([(p['old_value'],p['new_value'])for p in result['changes']],[('G2','F4'),('G2',None)])
            self.assertTrue(result['prefix_evidence']['538']['clear'])

    def test_erased_opening_and_end_glyphs_cannot_supply_their_context(self):
        case=ROOT/'round104/revised-six-v1/page-03'
        layout=load(case/'layout.json');tokens=load(case/'source.reading.json')['tokens']
        path=load(ROOT/'round103/source-gated-cases-v1/page-03/recovery-audit.json')['geometry_dir']
        geometry=load(Path(path)/'segmentation.json');gray=cv2.imread(str(case/'source.png'),0)
        for si,blocked in [(289,537),(100,538)]:
            erased=gray.copy();a,b,c,d=layout['syms'][si]['box'];erased[int(b)-3:int(d)+4,int(a)-3:int(c)+4]=255
            proofs,prefix,_=collect(erased,layout,tokens,geometry)
            _,audit=revise_context(layout,tokens,proofs,prefix)
            self.assertNotIn(blocked,[p['measure_symbol']for p in audit['changes']])

    def test_unexplained_prefix_ink_prevents_carry_override(self):
        case=ROOT/'round104/revised-six-v1/page-03';layout=load(case/'layout.json');tokens=load(case/'source.reading.json')['tokens']
        path=load(ROOT/'round103/source-gated-cases-v1/page-03/recovery-audit.json')['geometry_dir']
        geometry=load(Path(path)/'segmentation.json');gray=cv2.imread(str(case/'source.png'),0)
        gray[1965:1985,1232:1239]=0
        proofs,prefix,_=collect(gray,layout,tokens,geometry)
        self.assertFalse(prefix['538']['clear'])
        _,audit=revise_context(layout,tokens,proofs,prefix)
        self.assertNotIn(538,[p['measure_symbol']for p in audit['changes']])

    def test_repeated_revision_is_idempotent(self):
        geometry=load(ROOT/'round103/source-gated-cases-v1/page-03/recovery-audit.json')['geometry_dir']
        with tempfile.TemporaryDirectory()as tmp:
            one,two=Path(tmp)/'one',Path(tmp)/'two'
            revise(ROOT/'round104/revised-six-v1/page-03',geometry,one)
            again=revise(one,geometry,two)
            self.assertEqual(again['changes'],[])
            self.assertEqual((one/'source.musicxml').read_bytes(),(two/'source.musicxml').read_bytes())

    def test_wrong_geometry_source_is_rejected(self):
        import json
        with tempfile.TemporaryDirectory()as tmp:
            geometry=Path(tmp)/'geometry';geometry.mkdir()
            (geometry/'geometry-audit.json').write_text(json.dumps({'image_sha256':'0'*64}),encoding='utf8')
            with self.assertRaises(ValueError):
                revise(ROOT/'round104/revised-six-v1/page-03',geometry,Path(tmp)/'out')


if __name__=='__main__':unittest.main()
