import copy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
_paths=sys.path[:]
try:
    sys.path.insert(0,str(ROOT/'round103'))
    from test_missing_heads import fixture
finally:
    sys.path[:]=_paths
from scale_fusion import scale_sizes,fuse


def inputs():
    n,nt,a,at,heads,gray=fixture()
    primary=copy.deepcopy((a,at));primary[1]['7']['pos']['p']=.8
    return n,nt,[dict(size=1536,layout=primary[0],tokens=primary[1]),
                 dict(size=1504,layout=a,tokens=at)],heads,gray


class ScaleFusionTests(unittest.TestCase):
    def test_bounded_neighbor_size_is_derived_before_looking_at_score(self):
        self.assertEqual(scale_sizes(2112,96/65),[3104,3072])
        self.assertEqual(scale_sizes(2080,96/65),[3072,3040])
        self.assertEqual(scale_sizes(3072,1.5),[4096,4064])
        for factor in [0,1,2.1,float('nan')]:
            with self.assertRaises(ValueError):scale_sizes(2112,factor)

    def test_neighbor_supplies_strong_missing_head_without_relaxing_primary(self):
        args=inputs();old=copy.deepcopy(args);layout,tokens,audit=fuse(*args)
        self.assertEqual(len(audit['added']),1)
        self.assertEqual(audit['added'][0]['selected_size'],1504)
        self.assertEqual(args,old)
        self.assertEqual(layout['syms'][:-1],args[0]['syms'])
        self.assertEqual({k:tokens[k]for k in args[1]},args[1])

    def test_native_accidental_and_existing_rejected_head_are_not_replaced(self):
        args=list(inputs());args[0]['syms'][1]['box']=[94,95,106,105]
        args[1]['1']['real']['p']=.2
        layout,tokens,audit=fuse(*args)
        self.assertEqual(audit['added'],[]);self.assertEqual(tokens,args[1])

    def test_primary_owns_identical_claim_and_equivalent_tuplet_ratio(self):
        args=list(inputs());args[2][0]['tokens']['7']['pos']['p']=.999
        for i,ratio in enumerate(['3/2','6/4']):args[2][i]['tokens']['7'].update(tup={'v':ratio,'p':.99},onset=1/3)
        _,tokens,audit=fuse(*args)
        self.assertEqual(len(audit['added']),1)
        self.assertEqual(audit['added'][0]['selected_size'],1536)
        self.assertEqual(tokens['2']['tup']['v'],'3/2')

    def test_conflicting_strong_accidental_or_timing_claims_do_not_auto_select(self):
        for field in ['alter','onset','tup']:
            args=list(inputs());args[2][0]['tokens']['7']['pos']['p']=.999
            for view in args[2]:view['tokens']['7'].update(tup={'v':'none','p':1},onset=0,onset_p=.999)
            if field=='alter':args[2][1]['tokens']['7']['alter']['v']=-1
            elif field=='onset':args[2][1]['tokens']['7']['onset']=1
            else:args[2][1]['tokens']['7']['tup']['v']='3/2'
            _,_,audit=fuse(*args);self.assertEqual(audit['added'],[],field)
            self.assertEqual(len(audit['conflicts']),1)

    def test_weak_rhythm_disagreement_does_not_erase_strong_head_evidence(self):
        args=list(inputs());args[2][0]['tokens']['7']['pos']['p']=.999
        args[2][0]['tokens']['7'].update(tup={'v':'none','p':.91},onset=.5,onset_p=.8)
        args[2][1]['tokens']['7'].update(tup={'v':'3/2','p':.68},onset=.5,onset_p=.94)
        _,tokens,audit=fuse(*args)
        self.assertEqual(len(audit['added']),1)
        self.assertEqual(tokens['2']['tup']['v'],'none')
        self.assertEqual(len(audit['rhythm_review']),1)

    def test_unknown_tuplet_is_retained_without_inventing_a_fixed_ratio(self):
        args=list(inputs());args[2][0]['tokens']['7']['pos']['p']=.999
        for view in args[2]:view['tokens']['7']['tup']={'v':'other','p':.99}
        _,tokens,audit=fuse(*args)
        self.assertEqual(len(audit['added']),1)
        self.assertEqual(tokens['2']['tup']['v'],'other')
        args[2][1]['tokens']['7']['tup']={'v':'3/2','p':.99}
        self.assertEqual(fuse(*args)[2]['added'],[])

    def test_geometry_and_erased_head_guards_are_not_bypassed_by_multiple_scales(self):
        for change in ['geometry','ink']:
            args=list(inputs())
            if change=='geometry':args[3]=[]
            else:args[4]=[[255]*320 for _ in range(200)]
            self.assertEqual(fuse(*args)[2]['added'],[])

    def test_no_duplicate_sizes_or_unbounded_number_of_views(self):
        args=list(inputs());args[2][1]['size']=1536
        with self.assertRaises(ValueError):fuse(*args)
        args=list(inputs());args[2].append(copy.deepcopy(args[2][0]))
        with self.assertRaises(ValueError):fuse(*args)
        args=list(inputs());args[2][1]['size']=1472
        with self.assertRaises(ValueError):fuse(*args)


if __name__=='__main__':unittest.main()
