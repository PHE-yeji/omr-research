import json
from pathlib import Path
import sys
import unittest

import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont

from complete_clef_reader import read_complete

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from octave_lines import staff_lines


class CompleteClefTests(unittest.TestCase):
    def test_generic_fonts_lines_octaves_and_scan_line_widths(self):
        unit=20;staff={'points':[{'source_lines':[[30,140+unit*j]for j in range(5)]},
                               {'source_lines':[[350,140+unit*j]for j in range(5)]}]}
        shapes=[(0xe050,'G',2,0),(0xe062,'F',4,0),(0xe05c,'C',3,0),(0xe05c,'C',4,0),
                (0xe052,'G',2,-1),(0xe053,'G',2,1),(0xe064,'F',4,-1),(0xe065,'F',4,1)]
        for fontname in ['Bravura.otf','Leland.otf']:
            font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/fontname),80)
            for width in [1,3]:
                for code,sign,line,octave in shapes:
                    with self.subTest(font=fontname,width=width,code=hex(code),line=line):
                        image=Image.new('L',(400,400),255);draw=ImageDraw.Draw(image)
                        for j in range(5):draw.line((30,140+unit*j,350,140+unit*j),fill=0,width=width)
                        bbox=font.getbbox(chr(code),anchor='ls')
                        draw.text((120,140+unit*(5-line)),chr(code),font=font,fill=0,anchor='ls')
                        result=read_complete(np.asarray(image),staff,(120+(bbox[0]+bbox[2])/2,180))
                        self.assertTrue(result['accepted'],result)
                        self.assertEqual((result['sign'],result['line'],result['octave_change']),(sign,line,octave))

    def test_full_bass_header_is_not_rejected_by_its_own_small_fragment(self):
        case=ROOT/'round104/revised-six-v1/page-03'
        layout=json.loads((case/'layout.json').read_text(encoding='utf8'))
        gray=cv2.imread(str(case/'source.png'),0)
        audit=json.loads((ROOT/'round103/source-gated-cases-v1/page-03/recovery-audit.json').read_text(encoding='utf8'))
        geometry=json.loads((Path(audit['geometry_dir'])/'segmentation.json').read_text(encoding='utf8'))
        symbol=layout['syms'][289];x=(symbol['box'][0]+symbol['box'][2])/2;y=(symbol['box'][1]+symbol['box'][3])/2
        si=min(range(len(geometry['staffs'])),key=lambda i:abs(np.mean(staff_lines(geometry['staffs'][i],x))-(layout['staves'][5]['y0']+layout['staves'][5]['y1'])/2))
        result=read_complete(gray,geometry['staffs'][si],(x,y))
        self.assertTrue(result['accepted'],result)
        self.assertEqual((result['sign'],result['line'],result['octave_change']),('F',4,0))

    def test_empty_and_cropped_bass_body_cannot_seed_clef_state(self):
        case=ROOT/'round104/revised-six-v1/page-03';gray=cv2.imread(str(case/'source.png'),0)
        audit=json.loads((ROOT/'round103/source-gated-cases-v1/page-03/recovery-audit.json').read_text(encoding='utf8'))
        geometry=json.loads((Path(audit['geometry_dir'])/'segmentation.json').read_text(encoding='utf8'))
        staff=geometry['staffs'][5]
        for area in [(210,1980,275,2055),(210,1980,245,2055)]:
            erased=gray.copy();x0,y0,x1,y1=area;erased[y0:y1,x0:x1]=255
            self.assertFalse(read_complete(erased,staff,(240,2018))['accepted'])

    def test_percussion_and_tab_glyphs_do_not_become_pitch_clefs(self):
        unit=20;staff={'points':[{'source_lines':[[30,140+unit*j]for j in range(5)]},
                               {'source_lines':[[350,140+unit*j]for j in range(5)]}]}
        for fontname in ['Bravura.otf','Leland.otf']:
            font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/fontname),80)
            for code in [0xe069,0xe06d]:
                image=Image.new('L',(400,400),255);draw=ImageDraw.Draw(image)
                for j in range(5):draw.line((30,140+unit*j,350,140+unit*j),fill=0,width=3)
                bbox=font.getbbox(chr(code),anchor='ls');draw.text((120,180),chr(code),font=font,fill=0,anchor='ls')
                self.assertFalse(read_complete(np.asarray(image),staff,(120+(bbox[0]+bbox[2])/2,180))['accepted'])


if __name__=='__main__':unittest.main()
