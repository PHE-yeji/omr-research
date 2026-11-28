"""Manual source reading of complete cadenza, isolated from inference code."""
import argparse,collections,hashlib,json,re,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze

def parse_pitch(name):
    step,accidental,octave=re.fullmatch(r'([A-G])(bb|b|##|#)?(\d+)',name).groups()
    return (step,{None:0,'b':-1,'bb':-2,'#':1,'##':2}[accidental],int(octave))
def group(text):return sorted(parse_pitch(n) for n in text.split())
right_first=[group(x) for x in ['Fb4 Ab4','Eb4 G4','Ab4 Db5','G4 Bb4','Db5 Fb5','Bb4 Eb5',
                              'Fb5 Ab5','Eb5 G5','Ab5 Db6','G5 Bb5','Db6 Fb6','Bb5 Eb6',
                              'Fb6 Ab6','Eb6 G6','Ab6 Db7','G6 Bb6','Db7 Fb7','Bb6 Eb7',
                              'Db7 Fb7','Bb6 Eb7','Ab6 Db7','G6 Bb6','Fb6 Ab6','Eb6 G6',
                              'Fb6 Ab6','Eb6 G6','Db6 Fb6','Bb5 Eb6']]
left_first=[group(x) for x in 'Fb4 Eb4 Fb4 Eb4 Ab4 G4 Db5 Bb4 Fb5 Eb5 Ab5 G5 Db6 Bb5 Fb6 Eb6 Ab6 G6 Ab6 G6 Fb6 Eb6 Db6 Bb5 Db6 Bb5 Ab5 G5'.split()]
right_last=[group(x) for x in ['Ab5 Db6','G5 Bb5','Ab5 Db6','G5 Bb5','Fb5 Ab5','Eb5 G5',
                             'Db5 Fb5','Bb4 Eb5','Db5 Fb5','Bb4 Eb5','Ab4 Db5','G4 Bb4']]
right_last+=[group(x) for x in ['Ab4 Db5','G4 Bb4']]*12
left_last=[group(x) for x in 'Fb5 Eb5 Fb5 Eb5 Db5 Bb4 Ab4 G4 Ab4 G4 Fb4 Eb4'.split()]
left_last+=[group(x) for x in ['Fb4','Eb4']]*12
reference={'basis':'Manual reading of the real Rowy van Hest scanned PDF p2, complete last two systems. Octave signs and their terminal hooks checked; F-flat glyphs and their written-octave scope checked. Fingering 3 is not an octave sign.',
           'right_first':right_first,'left_first':left_first,'right_last':right_last,'left_last':left_last,
           'free_cadenza_policy':'No fixed performance seconds or invented tuplet ratio; nominal written eighths are notation placeholders.',
           'source_rest_order':{'first_RH':'quarter rest then 28 eighth attacks','first_LH':'2 eighths, quarter rest, treble clef, 26 eighth attacks',
                                'last_RH':'36 eighth attacks, quarter rest, quarter rest with fermata, D-natural5 quarter pickup',
                                'last_LH':'36 eighth attacks then dotted-half rest'}}
refdir=ROOT/'reference';refdir.mkdir(exist_ok=True)
(refdir/'liszt-cadenza-complete-manual.json').write_text(json.dumps(reference,indent=2))
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,default=ROOT/'round4/liebestraum3-p02.candidate.musicxml');ap.add_argument('--out',type=Path,default=ROOT/'round4/cadenza-verification.json');args=ap.parse_args()
candidate=args.candidate
primary=ROOT.parent/'reuse-validation/runs/liebestraum3-p02/source.musicxml'
stats,events=analyze(candidate);_,old=analyze(primary)
def pitch(e):return (e['step'],int(float(e['alter'])),int(e['octave']))
checks=[]
for mi,staff,expected in [(11,'1',right_first),(11,'2',left_first),(12,'1',right_last),(12,'2',left_last)]:
    selected=[e for e in events if e['measure_index']==mi and e['staff']==staff and e['type']=='eighth' and not e['rest']]
    by_onset=collections.defaultdict(list)
    for e in selected:by_onset[Fraction(e['onset'])].append(e)
    ordered=[sorted(pitch(e) for e in by_onset[t]) for t in sorted(by_onset)]
    assert ordered==expected,(mi,staff,ordered,expected)
    assert all(e['actual_notes'] is None and e['normal_notes'] is None and Fraction(e['duration'])==Fraction(1,2) for e in selected)
    expected_onsets=([Fraction(1)+Fraction(i,2)for i in range(28)] if mi==11 and staff=='1' else
                     [Fraction(0),Fraction(1,2)]+[Fraction(2)+Fraction(i,2) for i in range(26)] if mi==11 else
                     [Fraction(i,2)for i in range(36)])
    assert sorted(by_onset)==expected_onsets
    checks.append({'measure':mi,'staff':staff,'attacks_matched':len(expected),'heads_matched':len(selected),
                   'expected_heads':sum(map(len,expected)),'pitch_sequence_and_chords_exact':True,
                   'written_eighths_without_spurious_tuplets':True,'placeholder_onsets_match_source_rest_order':True})
assert sum(x['heads_matched'] for x in checks)==192
outro=[e for e in events if e['measure_index']==12 and not e['rest'] and e['type']!='eighth']
assert len(outro)==1 and pitch(outro[0])==('D',0,5) and Fraction(outro[0]['onset'])==20 and Fraction(outro[0]['duration'])==1
rests=[(e['measure_index'],e['staff'],e['onset'],e['duration'],e['type'],e['dots']) for e in events if e['measure_index'] in [11,12] and e['rest']]
assert sorted(rests)==sorted([(11,'1','0','1','quarter',0),(11,'2','1','1','quarter',0),
                             (12,'1','18','1','quarter',0),(12,'1','19','1','quarter',0),(12,'2','18','3','half',1)])
assert not stats['malformed']
schema_root=ROOT.parent/'optimal-omr/models/musicxml-schema'
class Resolver(etree.Resolver):
    def resolve(self,u,p,c):
        local=schema_root/u.split('/')[-1]
        if local.exists():return self.resolve_filename(str(local),c)
parser=etree.XMLParser(no_network=True);parser.resolvers.add(Resolver())
schema=etree.XMLSchema(etree.parse(str(schema_root/'musicxml.xsd'),parser));schema.assertValid(etree.parse(str(candidate)))
root=ET.parse(candidate).getroot()
target=[m for i,m in enumerate(root.findall('part/measure'),1) if i in [11,12]]
assert all(m.find('attributes/time/senza-misura') is not None for m in target)
nodes=[n for m in target for n in m.findall('note') if n.findtext('type')=='eighth']
assert len(nodes)==192 and all(n.find('type').get('size')=='cue' for n in nodes)
assert all(len(n.findall('beam'))==(0 if n.find('chord') is not None else 1) for n in nodes)
assert len(root.findall('.//octave-shift'))==4
audit=json.loads(candidate.with_suffix('.reconstruction-audit.json').read_text())
assert all(m['voice_end_placeholders_equal'] for m in audit['measures'])
def outside(ee):return [{k:v for k,v in e.items() if k!='accidental'} for e in ee if e['measure_index'] not in [11,12]]
assert outside(old)==outside(events)
before_count=sum(not e['rest'] and e['measure_index'] in [11,12] for e in old)
after_count=sum(not e['rest'] and e['measure_index'] in [11,12] for e in events)
old_spurious=sum(not e['rest'] and e['measure_index'] in [11,12] and e['actual_notes']=='3' for e in old)
result={'scope':'Complete last two cadenza systems on this PDF page; earlier measured prefix and other pages are outside manual accuracy claim.',
        'reference_used_for_inference':False,'cadenza_head_pitches_matched':192,'cadenza_head_pitches_expected':192,
        'quarter_pickup_pitch_matched':True,'complete_selected_pitched_events_matched':193,
        'primary_pitched_events':before_count,'candidate_pitched_events':after_count,'source_heads_recovered':after_count-before_count,
        'primary_triplet_tagged_pitched_notes':old_spurious,'candidate_spurious_triplet_tagged_notes':0,
        'checks':checks,'all_five_source_rests_and_order_matched':True,'treble_clef_change_preserved':True,
        'octave_shift_start_stop_pairs':2,'all_192_heads_in_single_beamed_cue_eighth_attacks':True,
        'non_target_measures_musical_events_unchanged':True,'xsd_valid':True,'fixed_performance_duration_claimed':False,
        'voice_end_written_placeholders':[m['voice_end_placeholders'] for m in audit['measures']],
        'remaining_algorithm_review_items':len(audit['remaining_review']),
        'new_work_independent_holdout':False,'general_goal_complete':False,
        'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest()}
args.out.parent.mkdir(exist_ok=True,parents=True);args.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
