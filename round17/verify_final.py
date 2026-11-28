"""Current entry evidence, same source artifacts, explicit unresolved measures."""
import collections,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round17';sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads((ROOT/p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=load('round17/op27-full-entry/manifest.json');assert len(manifest['pages'])==6
assert manifest['source_meter_document_identity']['source_page_identities_verified']
assert all(sha(r['path'])==r['sha256']for r in manifest['code'])
for f in ['round17/prior-regression-final/frozen.json','round17/final-controls-frozen.json','round17/prior-long-source-controls/frozen.json','round17/prior-op45-source-controls/frozen.json']:
    assert all(sha(r['path'])==r['sha256']for r in load(f)),f
reg=load('round17/prior-regression-verification.json');assert reg['byte_identical_pages']==33 and reg['op45_actual_entry_candidate_byte_identical']
ev=load('round17/op27-full-entry/evaluation60.json');native=load('round17/op27-native60-final/results.json');assert ev['complete_measure_pass']and native['complete_measure_pass']
candidate=Path(manifest['pages'][4]['candidate']);assert sha(candidate)==native['candidate_sha256']==ev['sha256']
assert (OUT/'op27-full-entry/page-05/source.candidate.musicxml').read_bytes()==(OUT/'op27-page05-v3/page-05/source.candidate.musicxml').read_bytes()
valid=schema();changes=[]
count=lambda ee:collections.Counter(json.dumps({k:v for k,v in e.items()if k!='accidental'},sort_keys=True)for e in ee)
for page,row in enumerate(manifest['pages'],1):
    current=Path(row['candidate']);old=ROOT/'round16/op27-full-entry-final/source-document-meter'/f'page-{page:02}.musicxml'
    valid.assertValid(etree.parse(str(current)));before=analyze(old)[1];after=analyze(current)[1]
    different=sorted(mi for mi in {e['measure_index']for e in before+after}if count([e for e in before if e['measure_index']==mi])!=count([e for e in after if e['measure_index']==mi]))
    if different:changes.append({'page':page,'measures':different})
assert changes==[{'page':5,'measures':[3]}],changes
root=ET.parse(candidate).getroot();m=root.findall('part/measure')[2];assert m.find('attributes/time/beats').text=='6'and m.find('attributes/time/beat-type').text=='8'and m.find('.//senza-misura')is None
expected_notes={'1':48,'2':12};ratios={}
for staff,count_notes in expected_notes.items():
    nn=[n for n in m.findall('note')if n.findtext('staff')==staff];assert len(nn)==count_notes and all(n.find('type').get('size')!='cue'for n in nn)
    if staff=='1':assert all(n.findtext('time-modification/actual-notes')=='48'and n.findtext('time-modification/normal-notes')=='12'for n in nn)
    else:assert all(n.find('time-modification')is None for n in nn)
controls={}
for name in ['parallel-controls-final','fingering-controls-final','prior-long-source-controls','prior-op45-source-controls']:
    r=load('round17/'+name+'/results.json');assert r['all_pass'];controls[name]=len(r['results'])
finger=load('round17/fingering-full-control/results.json');assert finger['all_pass']
dependencies=[ROOT/'accidental-cnn/fonts'/n for n in ['Bravura.otf','Leland.otf']]+[Path(r'C:\Windows\Fonts')/n for n in ['times.ttf','timesbd.ttf','timesi.ttf','timesbi.ttf','georgiab.ttf','cambriab.ttf','palab.ttf']]
(OUT/'font-dependencies.json').write_text(json.dumps([{'path':str(p),'sha256':sha(p),'redistributed':p.is_relative_to(ROOT)}for p in dependencies],indent=2))
result={'actual_complete_pdf_pages':6,'actual_current_case_entry_matches_full_pdf_entry':True,'whole_measure_source_notes':60,'exact_native_notes':60,
 'written_ratio':{'actual':48,'normal':12},'ordinary_companion_notes':12,'native_endpoint_quarters':'3','meter_restored':'6/8',
 'changed_music_from_round16':changes,'other_five_pages_and_other_page5_measures_preserved':True,'old33_pages_byte_identical':True,'op45_256_candidate_byte_identical':True,
 'op53_selected_checks':load('round17/op53-evaluation.json')['old_selected_checks_passed'],'op53_native_cadenza_notes':load('round17/op53-native/results.json')['exact_native_matches'],
 'source_controls':controls,'full_fingering_erasure_control_pass':True,'scope':'Development bar52 complete60 notes, not whole page or whole score',
 'remaining_known_failures':['Op27page4m8 and page5m2/m11 measured timing still not resolved','Uncertified clefs, general polyphony, cross-page octave lines, expressions','Need fresh unseen-score validation'],
 'general_goal_complete':False}
(OUT/'final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
