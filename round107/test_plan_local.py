import json
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as E
import cv2

from chord_plan import plan
from timeline import rewrite

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round106'))
from evaluate_piano import evaluate

load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))


def fixture(page=3):
    row=next(r for r in load(ROOT/'round106/cases38-v2/results.json')if r['work']=='manjianghong-c'and r['page']==page)
    case=Path(row['case']);candidate=ROOT/f'round106/full-exports38-v2/manjianghong-c/page-{page:02}/stage101/export/candidate.musicxml'
    groups=load(ROOT/'round106/source-physical-subgroups-page3-v1.json')if page==3 else load(ROOT/f'round107/full-exports38-v1/manjianghong-c/page-{page:02}/export/source-subgroups.json')
    graph=load(ROOT/'round106/source-physical-beams-page3-v1.json')if page==3 else load(ROOT/f'round107/full-exports38-v1/manjianghong-c/page-{page:02}/export/source-beams.json')
    return candidate,[cv2.imread(str(case/'source.png'),0),load(case/'layout.json'),load(case/'source.reading.json')['tokens'],
        load(Path(row['geometry'])/'segmentation.json'),E.parse(candidate).getroot(),load(candidate.with_name('audit.json'))['combined_native_owners'],
        dict(groups=groups['groups'],unit=graph['unit'])]


class LocalPlanTests(unittest.TestCase):
    def test_source_only_plan_repairs_fifteen_timing_fields_in_two_complete_chord_groups(self):
        candidate,args=fixture();result=plan(*args)
        self.assertEqual(len(result['proposals']),2,result['review'])
        new,audit=rewrite(candidate.read_bytes(),result['proposals'])
        self.assertEqual(len(audit['changed_notes']),15)
        import tempfile
        with tempfile.TemporaryDirectory()as d:
            target=Path(d)/'new.musicxml';target.write_bytes(new)
            actual=evaluate(target,load(ROOT/'round106/evaluation-only/piano-bars18-19-source-v1.json'))
            self.assertEqual([m['exact_events']for m in actual['measures']],[38,52])

    def test_erased_printed_three_does_not_supply_a_triplet_constraint(self):
        _,args=fixture();original=plan(*args);changed=args[0].copy()
        for p in original['proposals']:
            x,y,w,h=p['source_digit']['box'];changed[y-2:y+h+2,x-2:x+w+2]=255
        args[0]=changed
        self.assertEqual(plan(*args)['proposals'],[])

    def test_no_source_head_or_no_confident_start_anchor_refuses_its_group(self):
        for condition in ['head','anchor']:
            _,args=fixture()
            if condition=='head':args[0][2065:2087,1660:1689]=255
            else:args[2]['205']['onset_p']=.4
            proposals=plan(*args)['proposals']
            self.assertFalse(any(205 in[p for a in r['source_symbols']for p in a]for r in proposals),condition)

    def test_two_additional_complete_source_staff_measures_match_after_expanded_evidence(self):
        from collections import Counter
        from revise_export import load_fixed_views,sha
        from existing_readings import corroborate
        from evaluate import events
        reference=load(ROOT/'round107/evaluation-only/additional-four-source-bars-v2.json')['bars']
        key=lambda n:tuple(n[k]for k in ['pitch','onset','duration','staff','voice'])
        for page in [4,5]:
            with self.subTest(page=page):
                candidate,args=fixture(page);audit=load(candidate.with_name('audit.json'));case=Path(audit['case'])
                views,_=load_fixed_views(case,sha(case/'source.png'));proofs=corroborate(args[1],args[2],views)
                result=plan(*args,corroboration=proofs);xml,_=rewrite(candidate.read_bytes(),result['proposals'])
                for r in [r for r in reference if r['page']==page]:
                    found=[n for n in events(E.fromstring(xml).findall('part')[1])[r['local_measure']-1]if n['staff']==r['staff']and n['voice']==r['voice']]
                    self.assertEqual(Counter(map(key,found)),Counter(map(key,r['events'])))

    def test_weak_existing_head_real_still_requires_both_fixed_view_supports(self):
        from revise_export import load_fixed_views,sha
        from existing_readings import corroborate
        candidate,args=fixture(4);case=Path(load(candidate.with_name('audit.json'))['case'])
        args[2]['376']['real']['p']=.5
        views,_=load_fixed_views(case,sha(case/'source.png'))
        for selected in [views[:1],views]:
            proposals=plan(*args,corroboration=corroborate(args[1],args[2],selected))['proposals']
            covered=any(376 in[i for a in p['source_symbols']for i in a]for p in proposals)
            self.assertEqual(covered,len(selected)==2)

    def test_erasing_long_prefix_stem_removes_its_timing_anchor(self):
        candidate,args=fixture(5);positive=plan(*args)
        p=next(p for p in positive['proposals']if 357 in[i for aa in p['source_symbols']for i in aa])
        stem=p['prefix_anchor']['previous_written_value']['stem'];unit=args[1]['staves'][5]['sp']
        x=round(stem['x']);y=round((stem['free_y']+stem['head_y'])/2);args[0][y-3:y+4,x-round(.3*unit):x+round(.3*unit)+1]=255
        result=plan(*args)
        self.assertFalse(any(357 in[i for aa in p['source_symbols']for i in aa]for p in result['proposals']))


if __name__=='__main__':unittest.main()
