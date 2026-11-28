"""Compare complete 47-head crossed-staff run to actual source reading.

This verifier owns the manual reference. Inference does not import it.
Prefix chord is explicitly baseline-derived and outside the accuracy claim.
"""
import argparse,collections,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--folder',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    ref=json.loads((ROOT/'reference/rhapsody2-p5-cadenza47-manual.json').read_text())
    graph=json.loads((args.folder/'source-events.json').read_text());candidate=args.folder/'candidate.musicxml'
    aa=sorted([a for a in graph['attacks']if a['measure']==10],key=lambda a:a['x']);heads=[h for a in aa for h in a['heads']]
    assert len(heads)==47 and len({h['head_id']for h in heads})==47
    stats,events=analyze(candidate);run=[e for e in events if e['measure_index']==10 and e['voice']=='5' and not e['rest']]
    def pitch(e):return e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
    assert [pitch(e)for e in run]==ref['sounding_pitches']
    assert [e['staff']for e in run]==ref['physical_staffs']
    assert [Fraction(e['onset'])for e in run]==[Fraction(i,8)for i in range(47)]
    assert all(Fraction(e['duration'])==Fraction(1,8) and e['type']=='32nd' and not e['chord'] and not e['grace']for e in run)
    assert all(e['actual_notes']is None and e['normal_notes']is None for e in run)
    root=ET.parse(candidate).getroot();measure=root.find('part').findall('measure')[9]
    nn=[n for n in measure.findall('note')if n.findtext('voice')=='5']
    assert all(len(n.findall('beam'))==3 for n in nn)
    for level in ['1','2','3']:
        assert [n.findtext(f"beam[@number='{level}']")for n in nn]==['begin']+['continue']*45+['end']
    cc=[c for a in measure.findall('attributes')for c in a.findall('clef')if c.get('number')=='2'and c.get('print-object')!='no']
    assert any(c.findtext('sign')=='G'and c.findtext('line')=='2'for c in cc)
    assert measure.find('attributes/time/senza-misura')is not None
    assert not stats['malformed']
    _,before=analyze(Path(graph['primary']));targets=set(graph['targets'])
    content=lambda ee:[{k:v for k,v in e.items()if k!='accidental'}for e in ee if e['measure_index']not in targets]
    assert content(before)==content(events)
    prefix=[p for p in graph['source_prefix_accidental_evidence']if p['step']=='B'and p['written_octave']==4 and p['visible_glyph_classifier']['kind']=='sharp']
    assert prefix and run[34]['alter']=='1'
    result={'scope':'47-head complete quasi-cadenza run on Rhapsody2 PDF p5, excluding baseline-derived prefix chord and subsequent alternating system.',
       'source_checked_pitches_matched':47,'source_checked_pitches_expected':47,'physical_staff_sequence_exact':True,
       'one_logical_voice_across_both_staves':True,'source_order_onsets':True,'three_physical_beams_and_written_32nds':True,
       'true_natural_on_B2':True,'initial_visible_B_sharp4_carries_to_run_ordinal35':True,
       'treble_clef_change_on_lower_staff_preserved':True,'source_heads_in_baseline_LH_voice':sum(e['measure_index']==10 and e['voice']=='5'and not e['rest']for e in before),
       'fixed_tuplet_ratio_claimed':False,'performance_seconds':None,'nominal_written_endpoint':'47/8',
       'non_target_measures_musical_events_unchanged':True,'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),
       'prefix_chord_pitch_rhythm_source_certified':False,'independent_new_work':False,
       'automatic_publication_approved':False,'general_goal_complete':False}
    args.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
