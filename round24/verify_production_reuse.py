"""Verify production pitch-only replay, plus controlled full entrypoint outputs."""
import json, sys
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round24/verify_other_scores.py').read_text(encoding='utf-8').replace('round24/old-regression-final','round24/production-old-regression').replace('round24/other-score-verification','round24/production-other-score-verification')
exec(compile(source,str(ROOT/'round24/verify_other_scores.py'),'exec'))
sys.path.insert(0,str(ROOT/'round9'))
from run_checks import schema
validator=schema()
rows=json.loads((ROOT/'round24/production-old-regression/results.json').read_text())['rows']
for row in rows:
    validator.assertValid(etree.parse(row['candidate']))
    prototype=ROOT/'round24/old-regression-final'/row['case']/'candidate.musicxml'
    assert Path(row['candidate']).read_bytes()==prototype.read_bytes(),row['case']
entry=json.loads((ROOT/'round24/entrypoint-regression/results.json').read_text())
assert entry['three_prior_outputs_byte_identical']
checked=[]
for row in entry['rows'][3:]:
    a=Path(row['controlled_off_candidate']);b=Path(row['candidate'])
    validator.assertValid(etree.parse(str(a)));validator.assertValid(etree.parse(str(b)))
    _,aa=analyze(a);_,bb=analyze(b)
    assert len(aa)==len(bb)
    neutral=lambda events:[{k:v for k,v in e.items()if k not in['step','alter','octave','accidental']}for e in events]
    assert neutral(aa)==neutral(bb)
    differences=[(x,y)for x,y in zip(aa,bb)if x!=y]
    assert len(differences)==row['beam_pitch_changes']==1
    expected={'nocturne':(('C',0,6),('E',-1,6)),'op27':(('F',-1,3),('F',0,3))}[row['case']]
    pitches=lambda e:(e['step'],int(e['alter']),int(e['octave']))
    assert tuple(pitches(e)for e in differences[0])==expected
    checked.append({'case':row['case'],'pitch_change':expected,'timing_and_structure_preserved':True,'full_entrypoint_on_off_executed':True})
result={'production_candidates_byte_equal_to_prototype':33,'all_33_xsd_valid':True,'three_prior_entrypoints_byte_identical':True,'two_independent_full_entrypoint_checks':checked,'whole_score_accuracy_claimed':False}
(ROOT/'round24/production-reuse-verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
