import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from xml.etree import ElementTree as E

import numpy as np
from PIL import Image
from build_case import build,ROOT
from scale_fusion import fuse
sys.path.insert(0,str(ROOT/'round100'))
from evaluate import events,signature

load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))


def data(work,page):
    row=next(r for r in load(ROOT/'round106/paired-views38-v1/results.json')if r['work']==work and r['page']==page)
    native=Path(row['native_case']);views=[dict(size=v['size'],layout=load(Path(v['case'])/'layout.json'),
        tokens=load(Path(v['case'])/'source.reading.json')['tokens'])for v in row['views']]
    gray=np.asarray(Image.open(native/'source.png').convert('L'))
    return row,load(native/'layout.json'),load(native/'source.reading.json')['tokens'],views,


class LocalFusionTests(unittest.TestCase):
    def test_adjacent_scale_supplies_three_real_heads_on_source_page3(self):
        row,native,tokens,views=data('manjianghong-c',3)
        geometry=load(Path(row['geometry'])/'segmentation.json');gray=np.asarray(Image.open(Path(row['native_case'])/'source.png').convert('L'))
        a,at,primary=fuse(native,tokens,views[:1],geometry['heads'],gray)
        b,bt,paired=fuse(native,tokens,views,geometry['heads'],gray)
        self.assertEqual(len(primary['added']),11);self.assertEqual(len(paired['added']),14)
        self.assertEqual(b['syms'][:len(native['syms'])],native['syms'])
        self.assertEqual({k:bt[k]for k in tokens},tokens)
        fallback=[p for p in paired['added']if p['selected_size']==3072]
        self.assertEqual(len(fallback),3)
        erased=gray.copy()
        for p in fallback:
            x0,y0,x1,y1=p['box'];erased[int(y0)-2:int(y1)+3,int(x0)-2:int(x1)+3]=255
        self.assertEqual(len(fuse(native,tokens,views,geometry['heads'],erased)[2]['added']),11)

    def test_clean_exercise_natural_is_preserved_when_a_real_head_is_recovered(self):
        row,native,tokens,views=data('new-clean-2-4',1)
        g=load(Path(row['geometry'])/'segmentation.json');gray=np.asarray(Image.open(Path(row['native_case'])/'source.png').convert('L'))
        new,nt,audit=fuse(native,tokens,views,g['heads'],gray)
        self.assertEqual(new['syms'][:len(native['syms'])],native['syms'])
        self.assertEqual({k:nt[k]for k in tokens},tokens)
        self.assertEqual(len(audit['added']),1)
        with tempfile.TemporaryDirectory()as tmp:
            manifest=Path(tmp)/'views.json';manifest.write_text(json.dumps(row['views']),encoding='utf8')
            out=Path(tmp)/'case';build(row['native_case'],manifest,row['geometry'],out)
            actual=events(E.parse(out/'source.musicxml').getroot().find('part'))
            original=events(E.parse(Path(row['native_case'])/'source.musicxml').getroot().find('part'))
            self.assertEqual(actual[2],original[2])
            self.assertEqual(signature(actual[2][2]),('B4','3/4','1'))
            # Evaluation-only: the red-box source glyph is a beamed Bb4 sixteenth.
            self.assertEqual([signature(n)for n in actual[5]],[
                ('D5','1/4','0'),('C5','1/2','1/4'),('B(-1)4','1/4','3/4'),('A4','1','1')])
        erased=gray.copy();x0,y0,x1,y1=audit['added'][0]['box']
        erased[int(y0)-2:int(y1)+3,int(x0)-2:int(x1)+3]=255
        self.assertEqual(fuse(native,tokens,views,g['heads'],erased)[2]['added'],[])

    def test_different_source_hash_cannot_be_hidden_in_a_view_manifest(self):
        row,_,_,_=data('manjianghong-c',3)
        with tempfile.TemporaryDirectory()as tmp:
            manifest=Path(tmp)/'views.json';views=copy.deepcopy(row['views']);views[1]['source_sha256']='0'*64
            manifest.write_text(json.dumps(views),encoding='utf8')
            with self.assertRaises(ValueError):build(row['native_case'],manifest,row['geometry'],Path(tmp)/'out')

    def test_both_complete_clean_exercises_match_source_pitch_onset_and_duration(self):
        reference=load(ROOT/'round106/evaluation-only/clean-exercises-source-v2.json')['works']
        for work,expected in reference.items():
            with self.subTest(work=work),tempfile.TemporaryDirectory()as tmp:
                row,_,_,_=data(work,1)
                manifest=Path(tmp)/'views.json';manifest.write_text(json.dumps(row['views']),encoding='utf8')
                out=Path(tmp)/'case';build(row['native_case'],manifest,row['geometry'],out)
                actual=events(E.parse(out/'source.musicxml').getroot().find('part'))
                self.assertEqual([[signature(n)for n in m]for m in actual],
                                 [[signature(n)for n in m]for m in expected])


if __name__=='__main__':unittest.main()
