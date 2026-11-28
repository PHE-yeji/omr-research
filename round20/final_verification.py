"""Verify honest frozen-score failure and isolated experimental pitch fix."""
import collections,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round20';sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads((ROOT/p).read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen=load('round20/new-work/frozen-before-new-work.json');assert len(frozen)==114 and all(sha(r['path'])==r['sha256']for r in frozen)
first=load('round20/first-page-evaluation.json');native=load('round20/native-first/results.json');development=load('round20/native-development/results.json');controls=load('round20/pitch-controls/results.json');assert controls['all_pass']
assert load('round20/new-work/reference-intake.json')['after_first_inference_verified']
candidate=OUT/'first-inference/page-04/source.candidate.musicxml';experiment=OUT/'development-pitch-v1/candidate.musicxml'
assert sha(candidate)==load('round20/new-work/first-inference-frozen-result.json')['candidate_sha256']
before=analyze(candidate)[1];after=analyze(experiment)[1]
timing=lambda ee:collections.Counter(json.dumps({k:v for k,v in e.items()if k not in ['step','alter','octave','accidental']},sort_keys=True)for e in ee)
assert timing(before)==timing(after)
assert len(before)==len(after)
old=collections.Counter(json.dumps(e,sort_keys=True)for e in before);new=collections.Counter(json.dumps(e,sort_keys=True)for e in after)
missing=[json.loads(k)for k in(old-new).elements()];extra=[json.loads(k)for k in(new-old).elements()]
assert len(missing)==len(extra)==2 and all(e['measure_index']==10 for e in missing+extra)
valid=schema();valid.assertValid(etree.parse(str(candidate)));valid.assertValid(etree.parse(str(experiment)))
result={'date':'2026-11-12','work':'Chopin Op15No2 Noctave edition','selection':'last PDF page chosen before acquisition','source_pdf_pages':4,'selected_page':4,
 'frozen_files':114,'all_frozen_source_model_font_files_still_unchanged':True,'first_candidate_sha256':sha(candidate),
 'entire_source_page_note_events':244,'first_output_note_events':239,'direct_field_matches':69,
 'first_native_actual_timed_matches':native['totals']['actual_playback']['candidate']['exact_matches'],
 'first_native_written_control_matches':native['totals']['written_time_no_grace_control']['candidate']['exact_matches'],
 'expected_native_timed_events':237,'first_native_timed_output_events':231,'first_native_complete_bars':2,'total_bars':11,
 'frozen_new_work_full_page_pass':False,'isolated_development_pitch_changes':2,'development_native_written_matches':development['totals']['written_time_no_grace_control']['candidate']['exact_matches'],
 'development_native_actual_matches':development['totals']['actual_playback']['candidate']['exact_matches'],'development_expected_native_timed_events':237,'rhythm_fields_preserved_by_pitch_experiment':True,
 'prototype_controls':len(controls['results']),'prototype_integrated_into_production':False,
 'whole_score_or_any_score_zero_error_established':False,'general_goal_complete':False,
 'remaining_failures':['Net output-note deficit5; exact omissions and extra/wrong source-note/grace/polyphony identities need diagnosis','Printedbar57 is misclassified free and polyphonic timelines corrupted','Several lower-ledger pitches and octave scopes still wrong','One low-pitch mistake in printedbar61 remains after prototype, broad regression of the prototype unrun','Slurs/ties/expressions and previous unknown-duration ornament alignment remain unverified']}
(OUT/'final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
