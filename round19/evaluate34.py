"""Evaluation-only note inventory; unprinted ornament timing not scored exact."""
import argparse,collections,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
from lxml import etree
small=['Eb4','Ab4','Db5','Eb5','Ab5','Db6','Eb6','Ab6','Db7','Eb7','Db7','Ab6','Eb6','Db6','Ab5','Eb5','Db5','Ab4']
bass=['Ab1','Db4','Eb3','Db4','Ab3','Eb3','Ab2','Db4','Eb3','Db4','Ab3','Eb3']
opening=['Ab3','Db4','Eb4'];held=['Eb7']
reference={'scope':'Op27 PDFpage5 localm11 printed60,34 visible pitched roles:18 small notes,12 bass notes,3 opening chord tones,1 held high note',
 'basis':'Actual source crop and existing author relative-note source evaluated separately; source8va boundaries determine sounding register. Unprinted16*3/9 timing is NOT a fixed-ratio target.',
 'small_pitches':small,'ordinary_pitches':bass,'opening_chord':opening,'held_principals':held,'reference_used_by_inference':False,
 'small_note_exact_durations':None,'license':'CC BY-SA3.0 Mutopia486 Keith OHara/Scott Horne Debussy1915 edition'}
(ROOT/'reference/op27-bar60-34-source-inventory.json').write_text(json.dumps(reference,indent=2))
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
_,ee=analyze(a.candidate);ee=[e for e in ee if e['measure_index']==11 and not e['rest']]
pitch=lambda e:e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
right=[e for e in ee if e['staff']=='1'];left=[e for e in ee if e['staff']=='2'];ornaments=[pitch(e)for e in right if e['grace']];principals=[e for e in right if not e['grace']]
observed_open=sorted(pitch(e)for e in principals if Fraction(e['onset'])==0);observed_held=[pitch(e)for e in principals if Fraction(e['onset'])>0]
companion_pass=[pitch(e)for e in left]==bass and [Fraction(e['onset'])for e in left]==[Fraction(i,4)for i in range(12)]and all(Fraction(e['duration'])==Fraction(1,4)for e in left)
inventory=collections.Counter(pitch(e)for e in ee);expected=collections.Counter(small+bass+opening+held)
root=ET.parse(a.candidate).getroot();m=root.findall('part/measure')[10];assert all(n.find('time-modification')is None for n in m.findall('note'))
schema().assertValid(etree.parse(str(a.candidate)))
result={'candidate':str(a.candidate),'sha256':hashlib.sha256(a.candidate.read_bytes()).hexdigest(),'expected_source_pitches':34,'observed_source_pitches':len(ee),'matched_pitch_inventory':sum((inventory&expected).values()),
 'small_source_sequence_pass':ornaments==small,'actual_small_sequence':ornaments,'ordinary_companion_pitch_written_time_pass':companion_pass,
 'opening_chord_pass':observed_open==sorted(opening),'held_principal_pitch_pass':observed_held==held,
 'source_pitch_inventory_pass':inventory==expected,'small_note_duration_and_global_alignment_certified':False,'no_fixed_ratio_claimed':True,'editorial_grace_representation':True,
 'source_prefix_chord_verified_by_evaluation_only':True,'xsd_valid':True,'development_sample':True,'whole_score_accuracy_claimed':False,'general_goal_complete':False}
a.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
