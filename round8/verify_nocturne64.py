"""Evaluation-only full-run check against source-read author reference."""
import argparse,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round8')]
from xml_events import analyze
from run_checks import schema

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--folder',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    path=args.folder/'candidate.musicxml';ref=json.loads((ROOT/'reference/nocturne-op9-no2-cadenza64-manual-author-source.json').read_text())
    g=json.loads((args.folder/'source-events.json').read_text());stats,ee=analyze(path)
    run=[e for e in ee if e['measure_index']in[7,8]and e['staff']=='1'and not e['rest']and e['type']in['16th','eighth']]
    def pitch(e):return e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
    assert list(map(pitch,run))==ref['pitches']
    assert [e['type']for e in run]==ref['written_types']
    assert [Fraction(e['duration'])for e in run]==[Fraction(1,4)]*60+[Fraction(1,2)]*4
    assert all(not e['grace']and not e['chord']and e['actual_notes']is None and e['normal_notes']is None for e in run)
    a=[e for e in run if e['measure_index']==7];b=[e for e in run if e['measure_index']==8]
    assert len(a)==len(b)==32
    assert [Fraction(e['onset'])for e in a]==[Fraction(6)+Fraction(i,4)for i in range(32)]
    assert [Fraction(e['onset'])for e in b]==[Fraction(i,4)for i in range(28)]+[Fraction(7)+Fraction(i,2)for i in range(4)]
    aa=sorted([a for a in g['attacks']if a['staff']=='1'],key=lambda a:(a['measure'],a['staff_index'],a['x']))
    hh=[h for a in aa for h in a['heads']];assert len(hh)==64 and len({h['head_id']for h in hh})==64
    assert [h['octave_shift']for h in hh]==[1]*60+[0]*4
    assert [a['physical_beam_count']for a in aa]==ref['physical_beams']
    assert any(a.get('identity_context_from_adjacent_source_heads')for a in aa)
    schema().assertValid(__import__('lxml').etree.parse(str(path)));assert not stats['malformed']
    root=ET.parse(path).getroot();mm=root.findall('part/measure')
    for mi in [7,8]:assert mm[mi-1].find('attributes/time/senza-misura')is not None
    _,before=analyze(Path(g['primary']));content=lambda events:[{k:v for k,v in e.items()if k!='accidental'}for e in events if e['measure_index']not in g['targets']]
    assert content(before)==content(ee)
    result={'scope':'Complete right-hand 64-head free cadenza, PDF last two systems; prefix sustained chords and left-hand recognition outside pitch/rhythm certification.',
       'source_checked_pitches_matched':64,'source_checked_pitches_expected':64,
       'written_types_exact':True,'first60_written_16ths_last4_written_eighths':True,
       'first60_octave_up_last4_scope_stopped':True,'source_heads_unique':64,
       'cadenza_state_continues_across_source_system':True,'prefix_visible_flat_and_octave_context_scope_checked':True,
       'nominal_source_order_onsets_exact':True,'short_beam_group_missing_from_decoder_recovered_from_physical_ink':True,
       'non_target_measures_musical_events_unchanged':True,'xsd_valid':True,
       'reference_used_by_inference':False,'independent_new_work':False,
       'fixed_tuplet_ratio_claimed':False,'performance_seconds':None,
       'candidate_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
       'review_items':len(g['review']),'prefix_and_accompaniment_source_certified':False,
       'automatic_publication_approved':False,'general_goal_complete':False}
    args.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
