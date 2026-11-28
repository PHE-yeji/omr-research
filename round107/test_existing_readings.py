import copy
import unittest
from existing_readings import corroborate


def fixture():
    note=dict(i=0,cls='note_16th',box=[44,95,68,113],staff=0,bar=0)
    staff=dict(sp=20,y0=80,y1=160)
    layout=dict(width=320,height=240,syms=[note],staves=[staff])
    token=dict(real={'p':1},cls={'v':'note_16th','p':1},pos={'v':0,'p':1},voice={'v':1,'p':1},
               dots={'v':0,'p':1},grace={'v':'none','p':1})
    tokens={'0':copy.deepcopy(token)};tokens['0']['voice']['p']=.8
    views=[dict(size=size,layout=copy.deepcopy(layout),tokens={'0':copy.deepcopy(token)})for size in [1536,1504]]
    return layout,tokens,views


class ExistingReadingTests(unittest.TestCase):
    def test_two_strict_matching_views_corroborate_without_rewriting_native_probability(self):
        args=fixture();before=copy.deepcopy(args);proof=corroborate(*args)
        self.assertTrue(proof[0]['accepted']);self.assertEqual(len(proof[0]['support']),2)
        self.assertEqual(args,before)

    def test_weak_or_conflicting_view_does_not_certify_native_reading(self):
        for what in ['weak','voice','position','duplicate','missing']:
            layout,tokens,views=fixture()
            if what=='weak':views[1]['tokens']['0']['voice']['p']=.8
            elif what=='voice':views[1]['tokens']['0']['voice']['v']=2
            elif what=='position':views[1]['tokens']['0']['pos']['v']=1
            elif what=='duplicate':views[1]['layout']['syms'].append(copy.deepcopy(views[1]['layout']['syms'][0]))
            else:views.pop()
            self.assertFalse(corroborate(layout,tokens,views).get(0,{}).get('accepted',False),what)


if __name__=='__main__':unittest.main()
