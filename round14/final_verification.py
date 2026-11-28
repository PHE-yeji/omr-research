"""Final source-checked prior runs, immutable history, and14-page Op53 map."""
import collections,hashlib,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
out=ROOT/'round14';rows=json.loads((out/'final-verified/results.json').read_text());assert len(rows)==33
checks=[]
for name,measures,count in [('liebestraum-p2',[11,12],193),('liebestraum-p5',[4],96),('rhapsody-p5',[10],47),('nocturne',[7,8],64),('op27',[15],28),('arabesque',[1],12)]:
    before=analyze(ROOT/'round13/regression'/name/'candidate.musicxml')[1];after=analyze(out/'final-verified'/name/'candidate.musicxml')[1]
    scope=lambda ee:collections.Counter(json.dumps({k:v for k,v in e.items()if k!='accidental'},sort_keys=True)for e in ee if e['measure_index']in measures)
    assert scope(before)==scope(after),name
    checks.append({'case':name,'source_checked_selected_pitches_retained':count,'complete_selected_measure_musical_events_preserved':True,'whole_page_accuracy_claimed':False})
(out/'preserved440-verification.json').write_text(json.dumps({'selected_development_pitches_retained':440,'checks':checks},indent=2))
for name,expected in [('moonlight',200),('schubert',220),('pathetique-frozen',267),('mozart-frozen',230)]:
    row=next(x for x in rows if x['case']==name);assert row['previous_musical_events_preserved'];assert row['pitched_notes_after']==expected
pages=[{'page':page,'candidate':str(out/'final-verified'/f'op53-page-{page:02}'/'candidate.musicxml'),
    'model_stage':'Actual full14-page checkpoint509 baselines retained from round11; no model inference repeated',
    'postprocess_stage':'Current source reconstruction/accidental/clock/short-octave/local-rhythm/canonical writer with revalidated current beam geometry'}for page in range(1,15)]
(out/'op53-final-pages.json').write_text(json.dumps(pages,indent=2))
for page in[4,7,14]:
    actual=out/f'runner-op53-page{page:02}'/f'page-{page:02}'/'source.candidate.musicxml'
    assert actual.read_bytes()==Path(pages[page-1]['candidate']).read_bytes()
with zipfile.ZipFile(ROOT/'general-omr-round13-reusable-mozart230-pathetique267-tested-20261111.zip')as z:
    history=[]
    for page in range(1,15):
        file=ROOT.parent/'homr-cadenza/fresh-run/final'/f'page-{page:02}.musicxml';prior=z.read(f'historical-specialized-op53/page-{page:02}.musicxml');assert prior==file.read_bytes()
        history.append({'page':page,'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'unchanged':True})
(out/'historical-originals-integrity.json').write_text(json.dumps({'historical_specialized14_pages_unchanged':True,'pages':history},indent=2))
changed=[{'case':x['case'],'measures':x['musically_changed_measures_from_round13']}for x in rows if not x['previous_musical_events_preserved']]
assert {x['case']for x in changed}=={'op53-page-04','op53-page-07','op53-page-08','op53-page-14'},changed
result={'regression_pages':33,'xsd_all_valid':all(x['xsd_valid']for x in rows),'changed':changed,
    'other29_pages_musical_events_preserved':True,'old_source_checked_selected_pitches_retained':440,
    'actual_current_entrypoint_three_failed_pages_byte_match_final':True,'historical_specialized_outputs_unchanged':True,
    'new_op53p8_single_ledger_pitch_change':'Page8 localmeasure16 onset3/2 staff2 A1→B1; inspected actual source two low ledgers and five-line ruler. Outside previous51check/242cadenza scope.',
    'general_goal_complete':False}
(out/'final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
