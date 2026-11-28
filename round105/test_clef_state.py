import copy
import unittest
from clef_state import revise_context


def fixture():
    def symbol(i, cls, x, staff, bar):
        return dict(i=i, cls=cls, box=[x-3, 30, x+3, 55], staff=staff, bar=bar)
    syms=[dict(i=0,cls='measure',box=[0,20,100,60],staff=0,bar=0),
          dict(i=1,cls='measure',box=[100,20,200,60],staff=0,bar=1),
          symbol(2,'clef_F4',10,0,0),symbol(3,'note_eighth',25,0,0),
          symbol(4,'clef_G2',50,0,0),symbol(5,'clef_F4',80,0,0),
          symbol(6,'note_eighth',120,0,1),symbol(7,'clef_G2',150,0,1),
          symbol(8,'clef_F4',180,0,1)]
    layout=dict(syms=syms,staves=[dict(bars=[0,1],sp=10,y0=20,y1=60)])
    tokens={str(s['i']):dict(real={'p':.999},cls={'v':s['cls'],'p':.999})for s in syms}
    for i in [0,1]:tokens[str(i)].update(clef={'v':'G2','p':.99},key={'v':0,'p':1},time={'v':'4/4','p':1})
    proofs={str(i):dict(accepted=True,clef='F4')for i in [2,5,8]}
    proofs.update({str(i):dict(accepted=False)for i in [4,7]})
    prefix={'1':dict(clear=True)}
    return [layout,tokens,proofs,prefix]


class ClefStateTests(unittest.TestCase):
    def test_actual_opening_bass_and_prior_end_context_beat_internal_treble(self):
        args=fixture();old=copy.deepcopy(args);tokens,audit=revise_context(*args)
        self.assertEqual(tokens['0']['clef']['v'],'F4')
        self.assertIsNone(tokens['1']['clef']['v'])
        self.assertEqual([p['measure_symbol']for p in audit['changes']],[0,1])
        self.assertEqual(args,old)

    def test_only_measure_start_values_change_and_all_internal_clefs_survive(self):
        args=fixture();tokens,audit=revise_context(*args)
        for p in audit['changes']:tokens[str(p['measure_symbol'])]['clef']['v']=p['old_value']
        self.assertEqual(tokens,args[1])

    def test_real_printed_opening_change_is_kept(self):
        args=fixture();args[0]['syms'].append(dict(i=9,cls='clef_G2',box=[101,25,109,65],staff=0,bar=1))
        args[1]['9']=dict(real={'p':.999},cls={'v':'clef_G2','p':.999})
        args[2]['9']=dict(accepted=True,clef='G2')
        tokens,_=revise_context(*args)
        self.assertEqual(tokens['1']['clef']['v'],'G2')

    def test_missing_or_conflicting_opening_proof_does_not_seed_context(self):
        for change in ['missing','conflict']:
            args=fixture()
            if change=='missing':args[2]['2']['accepted']=False
            else:args[2]['2']['clef']='C3'
            # No later fully verified end clef either.
            args[2]['5']['accepted']=False
            tokens,audit=revise_context(*args)
            self.assertEqual(audit['changes'],[])
            self.assertEqual(tokens,args[1])

    def test_unclear_prefix_ink_blocks_carry_override(self):
        args=fixture();args[3]['1']['clear']=False
        tokens,audit=revise_context(*args)
        self.assertEqual(tokens['1']['clef']['v'],'G2')
        self.assertEqual(len(audit['changes']),1)

    def test_unconfirmed_last_internal_clef_blocks_propagation(self):
        args=fixture();args[2]['5']['accepted']=False
        tokens,_=revise_context(*args)
        self.assertEqual(tokens['1']['clef']['v'],'G2')

    def test_a_new_physical_system_needs_its_own_source_header(self):
        args=fixture();args[0]['staves'].append(dict(bars=[1],sp=10,y0=150,y1=190))
        args[0]['staves'][0]['bars']=[0]
        for s in args[0]['syms']:
            if s['bar']==1:s['staff']=1;s['bar']=0
        tokens,_=revise_context(*args)
        self.assertEqual(tokens['1']['clef']['v'],'G2')

    def test_a_declared_change_without_matching_internal_glyph_is_not_erased(self):
        args=fixture();args[1]['1']['clef']['v']='C3'
        tokens,_=revise_context(*args)
        self.assertEqual(tokens['1']['clef']['v'],'C3')

    def test_idempotence_and_no_changes_when_context_already_correct(self):
        args=fixture();args[1]['0']['clef']['v']='F4';args[1]['1']['clef']['v']=None
        tokens,audit=revise_context(*args)
        self.assertEqual(tokens,args[1]);self.assertEqual(audit['changes'],[])

    def test_unexamined_staves_are_not_reported_as_failed_pixel_reads(self):
        args=fixture();args[2]={}
        tokens,audit=revise_context(*args)
        self.assertEqual(tokens,args[1]);self.assertEqual(audit['review'],[])


if __name__=='__main__':unittest.main()
