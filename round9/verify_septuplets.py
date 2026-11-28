"""Evaluation-only 28-head measured tuplet source check."""
import argparse,collections,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round8')]
from xml_events import analyze
from run_checks import schema

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--folder',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--name',default='candidate.musicxml');args=ap.parse_args()
    candidate=args.folder/args.name;graph=json.loads((args.folder/'source-events.json').read_text())
    reference=json.loads((ROOT/'reference/op27-no2-last-two-septuplets-manual-author-source.json').read_text())
    stats,ee=analyze(candidate);selected=[e for e in ee if e['measure_index']==15 and e['staff']=='1'and not e['rest']]
    def pitch(e):return e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
    groups=collections.defaultdict(list)
    for e in selected:groups[Fraction(e['onset'])].append(e)
    assert len(groups)==14 and len(selected)==28
    assert [sorted(map(pitch,groups[t]))for t in sorted(groups)]==[sorted(x)for x in reference['expected_chords']]
    assert sorted(groups)==[Fraction(i*3,14)for i in range(14)]
    assert all(Fraction(e['duration'])==Fraction(3,14)and e['type']=='16th'and e['actual_notes']=='7'and e['normal_notes']=='6'for e in selected)
    assert sum(not e['chord']for e in selected)==sum(e['chord']for e in selected)==14
    assert max(Fraction(e['onset'])+Fraction(e['duration'])for e in selected)==3
    root=ET.parse(candidate).getroot();m=root.findall('part/measure')[14];nn=[n for n in m.findall('note')if n.findtext('staff')=='1']
    assert m.find('.//senza-misura')is None
    assert all(n.find('type').get('size')!='cue'for n in nn)
    assert len(m.findall(".//tuplet[@type='start']"))==len(m.findall(".//tuplet[@type='stop']"))==2
    assert all(len(n.findall('beam'))==(0 if n.find('chord')is not None else 2)for n in nn)
    assert len(m.findall('.//octave-shift'))==2
    schema().assertValid(__import__('lxml').etree.parse(str(candidate)));assert not stats['malformed']
    _,before=analyze(Path(graph['primary']));target=set(graph['targets'])
    content=lambda events:[{k:v for k,v in e.items()if k!='accidental'}for e in events if e['measure_index']not in target]
    assert content(before)==content(ee)
    assert [e for e in before if e['measure_index']==15 and e['staff']=='2']==[e for e in ee if e['measure_index']==15 and e['staff']=='2']
    proposal=next(iter(graph['measured_tuplet_measures'].values()))
    assert len(proposal['groups'])==2 and all(g['digit_evidence']['classification']['value']==7 for g in proposal['groups'])
    assert proposal['normal_count_supported_by_companion_physical_attacks']and proposal['companion_attack_count_per_group']==6
    result={'scope':'Complete two printed measured septuplet double-note groups on Op27 No2 final PDF page, local measure15; all other source events outside certification.',
      'source_checked_heads':28,'expected_heads':28,'source_checked_chord_attacks':14,
      'two_actual_printed_7_digits_read_independently':True,'source_companion_six_attack_groups_support_7_to_6':True,
      'all_exact_quarter_durations':'3/14','source_chord_order_and_onsets_exact':True,
      'measure_endpoint_quarters':'3','lower_staff_events_exactly_preserved':True,
      'source_original_meter':'6/8','candidate_retains_baseline_equivalent_length_meter':'3/4',
      'original_meter_engraving_restored':False,
      'second_group_actual_8va_scope_checked':True,'timing_mode':'measured_tuplets_not_free_cadenza',
      'non_target_musical_events_unchanged':True,'xsd_valid':True,'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),
      'independent_new_work':False,'reference_used_for_inference':False,'performance_seconds':None,
      'automatic_publication_approved':False,'general_goal_complete':False}
    args.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
