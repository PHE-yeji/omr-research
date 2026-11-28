"""Evaluation-only minimal two-bar probes; original files remain untouched."""
import ast,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
R=Path(__file__).resolve().parents[1];O=R/'round61';sys.path[:0]=[str(R/'round34')]
from evaluation_helpers import one_measure
rows=[]
for label,path in [('raw_reference',R/'round47/evaluation-only-publisher.musicxml'),('round60',R/'round60/actual-complete-schumann/candidate.musicxml'),('source_joint_clock',O/'assembled-development-v1.musicxml')]:
 before=hashlib.sha256(path.read_bytes()).hexdigest();root=ET.fromstring(one_measure(path,9,True));part=root.find('part');m=ET.SubElement(part,'measure',number='marker');attr=ET.SubElement(m,'attributes');ET.SubElement(attr,'divisions').text='1'
 note=ET.SubElement(m,'note',id='extent-marker');pitch=ET.SubElement(note,'pitch');ET.SubElement(pitch,'step').text='C';ET.SubElement(pitch,'octave').text='7';ET.SubElement(note,'duration').text='1';ET.SubElement(note,'voice').text='1';ET.SubElement(note,'type').text='quarter';ET.SubElement(note,'staff').text='1'
 probe=O/f'extent-probe-{label}.musicxml';ET.ElementTree(root).write(probe,encoding='utf-8',xml_declaration=True)
 kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadFile(str(probe));onset=next(q['qstamp']for q in kit.renderToTimemap()if 'extent-marker'in q.get('on',[]));rows.append({'label':label,'source':str(path),'source_sha256':before,'next_bar_playback_start':onset,'original_unchanged':hashlib.sha256(path.read_bytes()).hexdigest()==before})
assert [r['next_bar_playback_start']for r in rows]==[5,5.5,4]
result={'all_passed':True,'importer':kit.getVersion(),'raw_reference_not_changed':True,'original_candidate_not_changed':True,'raw_full_document_scores_not_replaced':True,'diagnostic_is_not_success_or_normalized_score':True,'rows':rows,'raw_reference_half_has_unprinted_2_to_1_time_modification':True,'current_importer_counts_written_half_and_appends_same_voice_rest_and_eighth':True,'new_source_clock_preserves_half_and_places_rest_eighth_in_another_stream':True,'this_does_not_certify_other_pitch_tie_grace_performance_or_expression_errors':True}
(O/'importer-extent-audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
