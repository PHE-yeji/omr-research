"""Evaluation-only source check of complete visible cross-staff handoff."""
import argparse,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--folder',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--name',default='candidate.musicxml');args=ap.parse_args()
    path=args.folder/args.name;ref=json.loads((ROOT/'reference/arabesque1-opening12-manual-author-source.json').read_text())
    graph=json.loads((args.folder/'source-events.json').read_text());stats,ee=analyze(path)
    first=[e for e in ee if e['measure_index']==1]
    def pitch(e):return e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
    assert len(first)==12 and list(map(pitch,first))==ref['visible_source_pitches_in_reading_time_order']
    assert [Fraction(e['onset'])for e in first]==[Fraction(i,3)for i in range(12)]
    assert [e['staff']for e in first]==['2']*3+['1']*6+['2']*3
    assert len({e['voice']for e in first})==1
    assert all(not e['rest']and not e['grace']and not e['chord']and e['duration']=='1/3'and e['type']=='eighth'and e['actual_notes']=='3'and e['normal_notes']=='2'for e in first)
    root=ET.parse(path).getroot();m=root.findall('part/measure')[0]
    assert m.find('.//senza-misura')is None
    assert len(m.findall(".//tuplet[@type='start']"))==len(m.findall(".//tuplet[@type='stop']"))==4
    assert m.findtext('attributes/time/beats')=='4'and m.findtext('attributes/time/beat-type')=='4'
    assert all(len(n.findall('beam'))==1 and n.find('type').get('size')!='cue'for n in m.findall('note'))
    schema().assertValid(__import__('lxml').etree.parse(str(path)));assert not stats['malformed']
    _,before=analyze(Path(graph['primary']))
    outside=lambda events:[{k:v for k,v in e.items()if k!='accidental'}for e in events if e['measure_index']not in graph['targets']]
    assert outside(before)==outside(ee)
    proposal=graph['measured_tuplet_measures'].get(1,graph['measured_tuplet_measures'].get('1'))
    assert proposal['mode']=='sequential_staff_handoff'and len(proposal['groups'])==4
    assert all(g['digit_evidence']['classification']['value']==3 for g in proposal['groups'])
    result={'scope':'Complete first measure visible12-note handoff on Debussy Arabesque1 Mutopia first PDF page; hidden engraving notes and other measures outside source accuracy scope.',
      'source_checked_pitches':12,'expected_visible_pitches':12,'all_actual_durations':'1/3',
      'actual_tuplet_ratio':'3:2','four_independent_source_digit_groups':True,
      'source_staff_order_exact':True,'one_shared_sequential_clock':True,'onsets_i_over_3':True,
      'source4_4_meter_retained':True,'endpoint_quarters':'4','non_target_musical_events_unchanged':True,
      'xsd_valid':True,'candidate_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
      'reference_used_by_inference':False,'independent_new_work':False,'performance_seconds':None,
      'all_polyphonic_tuplets_supported':False,'automatic_publication_approved':False,'general_goal_complete':False}
    args.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
