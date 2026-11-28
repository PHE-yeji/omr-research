import copy
import unittest
import cv2
import numpy as np

from source_chords import prove_group


def fixture():
    gray=np.full((240,360),255,np.uint8);syms=[];tokens={};heads=[];attacks=[]
    for attack,x in enumerate([70,170,270]):
        for member,y in enumerate([150,170]):
            cv2.ellipse(gray,(x,y),(12,9),0,0,360,0,-1)
            i=len(syms);syms.append(dict(i=i,cls='note_16th',box=[x-12,y-9,x+12,y+9],staff=0,bar=0))
            tokens[str(i)]=dict(real={'p':1},cls={'v':'note_16th','p':1},pos={'v':(120-y)/10,'p':1},
                voice={'v':1,'p':1},grace={'v':'none','p':1},dots={'v':0,'p':1},chord=float(member))
        cv2.line(gray,(x+12,43),(x+12,170),0,2)
        heads.append(dict(center=[x,160],size=[24,40]))
        attacks.append(dict(stem_x=x+12,head_ids=[attack],heads=[dict(head_id=attack,head_center=[x,160],stem_direction='up')]))
    cv2.rectangle(gray,(82,40),(282,46),0,-1);cv2.rectangle(gray,(82,54),(282,60),0,-1)
    layout=dict(width=360,height=240,syms=syms,staves=[dict(sp=20,y0=80,y1=160)])
    group=dict(id=0,attacks=attacks,attack_count=3,physical_beam_count=2,slope=0.,intercept=43.,x_start=82.,x_end=282.)
    return gray,layout,tokens,dict(heads=heads),group


class SourceChordTests(unittest.TestCase):
    def test_merged_region_supports_two_existing_heads_only_with_both_ink_and_stem(self):
        args=fixture();proof=prove_group(*args)
        self.assertTrue(proof['accepted'],proof)
        self.assertEqual(proof['symbol_groups'],[[0,1],[2,3],[4,5]])
        self.assertEqual(proof['geometry_region_count'],3)
        self.assertEqual(proof['native_head_count'],6)

    def test_erasing_any_head_or_breaking_one_stem_rejects_whole_group(self):
        for what in ['head','stem','beam']:
            args=list(fixture())
            if what=='head':args[0][140:160,56:84]=255
            elif what=='stem':args[0][95:105,78:87]=255
            else:args[0][35:65,120:150]=255
            self.assertFalse(prove_group(*args)['accepted'],what)

    def test_ambiguous_geometry_wrong_position_or_different_voice_rejects_group(self):
        for what in ['geometry','position','voice']:
            args=list(fixture())
            if what=='geometry':
                args[3]['heads'].append(copy.deepcopy(args[3]['heads'][0]));args[4]['attacks'][0]['head_ids'].append(3)
            elif what=='position':args[2]['0']['pos']['v']=0
            else:args[2]['1']['voice']['v']=2
            self.assertFalse(prove_group(*args)['accepted'],what)

    def test_two_native_ids_on_the_same_physical_head_do_not_certify_two_bodies(self):
        args=list(fixture());duplicate=copy.deepcopy(args[1]['syms'][0]);duplicate['i']=6
        args[1]['syms'].append(duplicate);args[2]['6']=copy.deepcopy(args[2]['0']);args[2]['6']['chord']=1.
        self.assertFalse(prove_group(*args)['accepted'])

    def test_shifted_geometry_centroid_uses_its_real_region_extent_and_complete_stem(self):
        args=list(fixture());args[3]['heads'][0]['center'][0]=79;args[3]['heads'][0]['size'][0]=30
        self.assertTrue(prove_group(*args)['accepted'])
        args[3]['heads'][0]['center'][0]=120
        self.assertFalse(prove_group(*args)['accepted'])

    def test_retained_voice_label_uses_unique_physical_stems_even_if_model_voice_is_uncertain(self):
        args=list(fixture())
        for t in args[2].values():t['voice']['p']=.1
        self.assertTrue(prove_group(*args)['accepted'])

    def test_a_real_opposite_stem_vetoes_a_single_voice_clock_even_with_confident_tokens(self):
        args=list(fixture());cv2.line(args[0],(58,150),(58,215),0,2)
        self.assertFalse(prove_group(*args)['accepted'])

    def test_physical_head_groups_do_not_reuse_obsolete_model_chord_root_flags(self):
        args=list(fixture())
        for t in args[2].values():t['chord']=1.
        self.assertTrue(prove_group(*args)['accepted'])


if __name__=='__main__':unittest.main()
