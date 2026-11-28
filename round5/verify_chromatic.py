"""Independent 96-pitch and written-free-rhythm source reference evaluation."""
import collections,hashlib,json,re,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
reference=json.loads((ROOT/'reference/liszt-p5-chromatic-manual.json').read_text())
candidate=ROOT/'round5/runner-p5/liebestraum3-p05/free-cadenza.candidate.musicxml'
primary=ROOT.parent/'reuse-validation/runs/liebestraum3-p05/source.musicxml'
graph=json.loads((candidate.parent/'source-events.json').read_text())
stats,events=analyze(candidate);_,old=analyze(primary);mi=reference['local_measure']
def pitch(e):return e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
checks=[]
for staff,hand in [('1','right'),('2','left')]:
    ee=[e for e in events if e['measure_index']==mi and e['staff']==staff and not e['rest']]
    ee.sort(key=lambda e:Fraction(e['onset']));actual=[pitch(e)for e in ee];expected=reference[hand]['sounding_pitches']
    assert actual==expected,(hand,[(i,a,b)for i,(a,b)in enumerate(zip(actual,expected))if a!=b])
    assert len(ee)==48 and all(e['type']=='eighth'and Fraction(e['duration'])==Fraction(1,2)and e['actual_notes']is None for e in ee)
    assert [Fraction(e['onset'])for e in ee]==[Fraction(i,2)for i in range(48)]
    checks.append({'hand':hand,'pitches_matched':48,'pitches_expected':48,'source_pitch_sequence_exact':True,'48_written_eighth_attacks_without_fixed_tuplet_ratio':True})
root=ET.parse(candidate).getroot();measure=root.find('part').findall('measure')[mi-1]
assert measure.find('attributes/time/senza-misura')is not None
assert len(measure.findall('note'))==96
assert all(n.find('type').get('size')=='cue'and len(n.findall('beam'))==1 for n in measure.findall('note'))
assert len(measure.findall('.//octave-shift'))==4
before=[{k:v for k,v in e.items()if k!='accidental'}for e in old if e['measure_index']!=mi]
after=[{k:v for k,v in e.items()if k!='accidental'}for e in events if e['measure_index']!=mi]
assert before==after
schema_dir=ROOT.parent/'optimal-omr/models/musicxml-schema'
class Resolver(etree.Resolver):
    def resolve(self,u,p,c):
        local=schema_dir/u.split('/')[-1]
        if local.exists():return self.resolve_filename(str(local),c)
parser=etree.XMLParser(no_network=True);parser.resolvers.add(Resolver());schema=etree.XMLSchema(etree.parse(str(schema_dir/'musicxml.xsd'),parser));schema.assertValid(etree.parse(str(candidate)))
baseline=[e for e in old if e['measure_index']==mi and not e['rest']]
result={'scope':'Complete selected 48-attack-per-hand chromatic cadenza on PDF page5; surrounding measures are unchanged baseline, not independently pitch-certified.',
        'source_read_reference_revision':reference['source_identity_recheck'],'reference_used_for_inference':False,
        'cadenza_pitches_matched':96,'cadenza_pitches_expected':96,'checks':checks,
        'baseline_pitched_notes':len(baseline),'candidate_pitched_notes':96,
        'baseline_triplet_tagged_notes':sum(e['actual_notes']=='3'for e in baseline),
        'candidate_triplet_tagged_notes':0,'source_sharps_naturals_flats_and_carry_scope_checked':True,
        'two_octave_scope_boundaries_checked':True,'all_other_measures_musical_events_unchanged':True,
        'nominal_voice_end_placeholders':{'1':'24','2':'24'},'fixed_performance_seconds_claimed':False,
        'review_items':len(graph['review']),'automatic_publication_approved':False,
        'xsd_valid':True,'independent_new_work':False,'general_goal_complete':False,
        'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest()}
(ROOT/'round5/p5-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
