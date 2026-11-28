"""Verify full entrypoint meter repair independently of glyph proposals."""
import collections,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round32'
sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen=load(OUT/'production-frozen.json');assert len(frozen)==79 and all(sha(r['path'])==r['sha256'] for r in frozen)
old=load(OUT/'full-before-meter-fix/manifest.json');new=load(OUT/'full-final/manifest.json')
meter=load(OUT/'full-final/source-document-meter/results.json');assert len(old['pages'])==len(new['pages'])==len(meter['pages'])==5
assert new['source_meter_document_identity']['source_page_identities_verified']
validator=schema();rows=[]
for i,(a,b,g) in enumerate(zip(old['pages'],new['pages'],meter['pages']),1):
    p,q=Path(a['candidate']),Path(b['candidate']);validator.assertValid(etree.parse(str(q)))
    assert analyze(p)[1]==analyze(q)[1]
    assert sha(b['candidate_before_source_meter'])==sha(a['candidate_before_source_meter'])
    assert g['note_rest_events_preserved'] and not g['review']
    assert g['context']['numerator']==12 and g['context']['denominator']==8
    rows.append({'page':i,'candidate':str(q),'candidate_sha256':sha(q),'pre_meter_candidate_identical_to_frozen_round31':True,'all_note_rest_events_unchanged':True,'source_meter_changes':g['changes'],'review':g['review']})
assert sum(len(r['source_meter_changes']) for r in rows)==7
candidate=Path(new['pages'][-1]['candidate']);_,events=analyze(candidate)
expected=load(ROOT/'round29/unseen-op55no2/reference-events.json')
fields=['measure_index','staff','onset','duration','rest','grace','step','alter','octave','type','actual_notes','normal_notes']
rhythm=['measure_index','staff','onset','duration','type','actual_notes','normal_notes','grace']
counter=lambda e,kk:collections.Counter(tuple(r[k] for k in kk)for r in e if not r['rest'])
matches=sum((counter(events,fields)&counter(expected,fields)).values());assert matches==201
assert counter(events,rhythm)==counter(expected,rhythm) and sum(counter(events,rhythm).values())==202
assert sha(ROOT/'round29/unseen-op55no2/first-inference/page-05/source.candidate.musicxml')=='49ab3ab06653db029d7c12999d19e6b27cd55d45d64d8063fec34956f0fd5044'
result={'full_pdf_pages':5,'frozen_production_files':79,'all_code_unchanged':True,'source_meter':[12,8],'source_meter_replacements':7,'note_rest_events_unchanged_all_pages':True,'last_page_strict_pitch_time':[matches,202],'last_page_note_rhythm_fields_only':[202,202],'pdf_reference_octave_discrepancy_preserved':True,'original_first_result_preserved':[102,202],'absence_of_later_meter_changes_certified':False,'rows':rows,'general_goal_complete':False}
(OUT/'full-meter-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
