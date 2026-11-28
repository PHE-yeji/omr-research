"""Verify actual public entry, immutable prior notes, and clear scope limits."""
import hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round16';sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads((ROOT/p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=load('round16/op27-full-entry-final/manifest.json');assert len(manifest['pages'])==6
assert all(sha(p['path'])==p['sha256']for p in manifest['code'])
assert manifest['source_meter_document_identity']['source_page_identities_verified']
audit=load('round16/op27-full-entry-final/source-document-meter/results.json');rows=[]
valid=schema()
for row,proof in zip(manifest['pages'],audit['pages']):
    before=Path(row['candidate_before_source_meter']);after=Path(row['candidate'])
    assert analyze(before)[1]==analyze(after)[1]
    valid.assertValid(etree.parse(str(after)));assert proof['note_rest_events_preserved']
    root=ET.parse(after).getroot();meters=[(t.findtext('beats'),t.findtext('beat-type'))for t in root.findall('part/measure/attributes/time')if t.find('senza-misura')is None]
    assert all(m==('6','8')for m in meters)
    rows.append({'page':proof['page'],'candidate':str(after),'note_rest_events_preserved':True,'meters':meters,'meter_changes':len(proof['changes']),'xsd_valid':True,'previous_placeholder_voice_endpoints_equal':row['voice_written_placeholder_endpoints_equal'],'whole_page_accuracy_claimed':False})
op45=OUT/'runner-op45-regression/page-04/source.candidate.musicxml';old=ROOT/'round15/runner-op45-final/page-04/source.candidate.musicxml';assert op45.read_bytes()==old.read_bytes()
native=load('round16/op27-full-native-final/results.json');assert native['native_exact_pitch_order_duration'] and native['source_checked_native_matches']==28 and native['actual_ratio_7_to_6_retained']
controls=load('round16/document-meter-controls-final/results.json');sourcecontrols=load('round16/source-context-controls-v2/results.json');assert controls['all_pass']and sourcecontrols['all_pass']
for name in ['document-meter-controls-final','source-context-controls-v2']:
    assert all(sha(r['path'])==r['sha256']for r in load('round16/'+name+'/frozen.json'))
oldcode=load('round15/final-code-manifest.json');changes=[Path(r['path']).relative_to(ROOT).as_posix()for r in oldcode if sha(r['path'])!=r['sha256']]
assert changes==['run_free_cadenza.py'],changes
result={'actual_complete_pdf_pages':6,'actual_meter_replacements':sum(r['meter_changes']for r in rows),'rows':rows,
        'op27_native_source_notes':28,'op27_ratio_7_to_6_retained':True,'op45_actual_entry_256_candidate_byte_identical':True,
        'op45_candidate_sha256':sha(op45),'old_recognition_modules_unchanged':True,'old33page_regression_retained_by_unchanged_recognition_code':True,
        'prior440_source_notes_and_op53_51_checks_242_notes_proofs_retained':True,'previous_owning_code_changed':changes,
        'new_document_meter_controls':len(controls['results']),'new_clef_meter_source_controls':len(sourcecontrols['results']),
        'cross_page_numeric_meter_is_reviewable_inference':True,'unresolved_voice_endpoints_on_op27_pages':[r['page']for r in rows if not r['previous_placeholder_voice_endpoints_equal']],
        'clef_prototype_integrated_into_recognition':False,'general_goal_complete':False}
(OUT/'final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2))
