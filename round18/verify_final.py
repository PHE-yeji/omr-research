"""Verify current source whole-page entry versus precise target scope."""
import collections,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round18';sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads((ROOT/p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=load('round18/op27-full-entry/manifest.json');assert len(manifest['pages'])==6
for f in ['round18/prior-regression-final/frozen.json','round18/production-controls-frozen.json','round18/translation-control/frozen.json']:
    assert all(sha(r['path'])==r['sha256']for r in load(f)),f
assert all(sha(r['path'])==r['sha256']for r in manifest['code'])
valid=schema();changes=[];count=lambda ee:collections.Counter(json.dumps(e,sort_keys=True)for e in ee)
for page,row in enumerate(manifest['pages'],1):
    current=Path(row['candidate']);old=ROOT/'round17/op27-full-entry/source-document-meter'/f'page-{page:02}.musicxml';valid.assertValid(etree.parse(str(current)))
    before=analyze(old)[1];after=analyze(current)[1]
    diff=sorted(mi for mi in {e['measure_index']for e in before+after}if count([e for e in before if e['measure_index']==mi])!=count([e for e in after if e['measure_index']==mi]))
    if diff:changes.append({'page':page,'measures':diff})
assert changes==[{'page':4,'measures':[8]}],changes
candidate=Path(manifest['pages'][3]['candidate']);ev=load('round18/op27-full-entry/evaluation30.json');native=load('round18/native-final/results.json');assert ev['complete_measure_pass']and native['complete_measure_pitch_written_rhythm_pass']
assert sha(candidate)==ev['candidate_sha256']==native['candidate_sha256']
assert (OUT/'op27-full-entry/page-04/source.candidate.musicxml').read_bytes()==(OUT/'runner-page04-v1/page-04/source.candidate.musicxml').read_bytes()
root=ET.parse(candidate).getroot();m=root.findall('part/measure')[7];assert (m.findtext('attributes/time/beats'),m.findtext('attributes/time/beat-type'))==('6','8');assert m.find('.//senza-misura')is None
nn=m.findall('note');assert len(nn)==30 and sum(n.find('grace')is not None for n in nn)==1
tuplets=[n for n in nn if n.find('time-modification')is not None];assert len(tuplets)==15 and all(n.findtext('time-modification/actual-notes')=='3'and n.findtext('time-modification/normal-notes')=='2'for n in tuplets)
assert len(m.findall(".//tuplet[@type='start']"))==len(m.findall(".//tuplet[@type='stop']"))==5
reg=load('round18/prior-regression-verification.json');assert reg['byte_identical_pages']==33 and reg['op45_actual_entry_candidate_byte_identical']
controls={}
for directory in ['stack-controls-production','partial-controls-production']:
    r=load('round18/'+directory+'/results.json');assert r['all_pass'];controls[directory]=len(r['results'])
assert load('round18/translation-control/results.json')['exact_source_event_identities_and_written_times_preserved']
result={'actual_complete_pdf_pages':6,'actual_cached_entry_matches_pdf_entry':True,'target_written_pitched_roles':30,'target_source_normal_heads':28,'target_extra_shared_quarter_role':1,'target_grace_notes':1,
 'native_written_timed_roles':29,'native_grace_identity_preserved':True,'native_written_time_control_removes_grace_only_in_evaluation_copy':True,'unmodified_playback_exact_matches':native['unmodified_playback']['exact_matches'],'unmodified_playback_expected_timed_roles':29,
 'unmodified_playback_difference':'Importer gives grace a playback duration and shortens/delays first F#6; deliverable retains eighth written value and grace. No exact grace performance seconds claimed.',
 'meter':'6/8','printed_triplet_groups':5,'ratio':'3:2','changed_music_from_round17':changes,'other5_pages_and_other_page4_measures_byte_music_preserved':True,
 'old33_pages_byte_identical':True,'op45_256_candidate_byte_identical':True,'op53_selected_checks':load('round18/op53-evaluation.json')['old_selected_checks_passed'],'op53_native_cadenza_notes':load('round18/op53-native/results.json')['exact_native_matches'],
 'op27_bar52_native60_candidate_byte_identical':Path(manifest['pages'][4]['candidate']).read_bytes()==(ROOT/'round17/op27-full-entry/source-document-meter/page-05.musicxml').read_bytes(),
 'source_controls':controls,'full_geometry_translation_invariance':True,'remaining_known_failures':['Op27page5localm2 and m11 still have unresolved timing','Incomplete clef pixel validation, cross-page octave lines, arbitrary polyphony, ties/slurs/dynamics','Fresh unseen-score validation remains'],
 'general_goal_complete':False}
assert result['op27_bar52_native60_candidate_byte_identical']
(OUT/'final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
