import copy
import json
import unittest
import tempfile
from pathlib import Path
from source_whole_flags import plan
from test_whole_shapes import fixture, ROOT

def example():
    case,layout,gray=fixture()
    seg=ROOT/'round72/homr-first-v1/jiewo/page-05/segmentation.json'
    return case,seg,gray

def pairs(result):
    return [(p['root_symbol'],p['member_symbol'])for p in result['proposals']]

class WholeFlagTests(unittest.TestCase):
    def test_actual_two_whole_bodies_same_onset_restore_missing_member_flag(self):
        case,seg,gray=example()
        result=plan(case,seg,gray)
        self.assertIn((103,55),pairs(result))
        p=next(p for p in result['proposals']if p['member_symbol']==55)
        self.assertEqual(p['changes'],[{'symbol':55,'old_chord_score':.1813,'new_chord':True}])
        self.assertEqual(p['source_context']['key'],-6)

    def test_erased_root_body_cannot_trigger_restoration(self):
        case,seg,gray=example()
        gray[2309:2337,886:919]=255
        self.assertNotIn((103,55),pairs(plan(case,seg,gray)))

    def test_different_original_onsets_are_not_a_chord(self):
        case,seg,gray=example()
        tokens=json.loads((case/'source.reading.json').read_text(encoding='utf-8'))['tokens']
        tokens['55']['onset']=1.0
        self.assertNotIn((103,55),pairs(plan(case,seg,gray,tokens)))

    def test_different_source_voices_are_not_merged(self):
        case,seg,gray=example()
        tokens=json.loads((case/'source.reading.json').read_text(encoding='utf-8'))['tokens']
        tokens['55']['voice']['v']=2
        self.assertNotIn((103,55),pairs(plan(case,seg,gray,tokens)))

    def test_other_written_value_is_not_promoted_to_whole(self):
        case,seg,gray=example()
        tokens=json.loads((case/'source.reading.json').read_text(encoding='utf-8'))['tokens']
        tokens['55']['cls']['v']='note_half'
        self.assertNotIn((103,55),pairs(plan(case,seg,gray,tokens)))

    def test_without_independent_group_region_no_chord_override(self):
        case,seg,gray=example()
        data=json.loads(seg.read_text(encoding='utf-8'))
        data['heads']=[]
        with tempfile.TemporaryDirectory()as directory:
            path=Path(directory)/'segmentation.json'
            path.write_text(json.dumps(data),encoding='utf-8')
            self.assertNotIn((103,55),pairs(plan(case,path,gray)))

    def test_conflicting_source_clef_prevents_pitch_restoration(self):
        case,seg,gray=example()
        tokens=json.loads((case/'source.reading.json').read_text(encoding='utf-8'))['tokens']
        tokens['522']['clef']['v']='F4'
        self.assertNotIn((103,55),pairs(plan(case,seg,gray,tokens)))

if __name__=='__main__':
    unittest.main()
