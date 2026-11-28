"""Evaluate post-reference development separately from the sealed first test."""
import collections,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
from lxml import etree
OUT=ROOT/'round30';UN=ROOT/'round29/unseen-op55no2';candidate=OUT/'op55-development.musicxml';expected=json.loads((UN/'reference-events.json').read_text());baseline=UN/'first-inference/page-05/source.candidate.musicxml'
schema().assertValid(etree.parse(str(candidate)))
fields=['measure_index','staff','onset','duration','rest','grace','step','alter','octave','type','actual_notes','normal_notes'];counter=lambda e:collections.Counter(tuple(n[k]for k in fields)for n in e if not n['rest'])
before=analyze(baseline)[1];after=analyze(candidate)[1];rows=[]
prefix=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').split('rows=[]\nfor mi')[0];ns={'__file__':str(ROOT/'round20/verify_native_page.py')};exec(compile(prefix,'native-helper.py','exec'),ns)
for mi in range(1,11):
    ee=[e for e in expected if e['measure_index']==mi];oo=[e for e in after if e['measure_index']==mi];bb=[e for e in before if e['measure_index']==mi];ref,rg=ns['read'](ns['excerpt'](UN/'evaluation-only-last-page.musicxml',mi,False));obs,og=ns['read'](ns['excerpt'](candidate,mi,False));rows.append({'source_label':mi+57,'expected':sum(counter(ee).values()),'observed':sum(counter(oo).values()),'strict_matches':sum((counter(ee)&counter(oo)).values()),'native_matches':sum((ref&obs).values()),'complete':ref==obs and rg==og,'all_events_unchanged':oo==bb})
assert all(r['all_events_unchanged']for r in rows[1:])
unchanged_fields=['part','measure_index','staff','voice','grace','chord','step','alter','octave','accidental']
for staff in ['1','2']:
    a=[e for e in before if e['measure_index']==1 and e['staff']==staff and not e['rest']];b=[e for e in after if e['measure_index']==1 and e['staff']==staff and not e['rest']]
    assert [{k:n[k]for k in unchanged_fields}for n in a]==[{k:n[k]for k in unchanged_fields}for n in b]
first=json.loads((UN/'first-inference-frozen-result.json').read_text());assert hashlib.sha256(Path(first['candidate']).read_bytes()).hexdigest()==first['candidate_sha256']
result={'post_reference_development':True,'rows':rows,'strict_matches':sum(r['strict_matches']for r in rows),'native_matches':sum(r['native_matches']for r in rows),'expected':202,'complete_bars':sum(r['complete']for r in rows),'untouched_other9_measures':True,'pitches_accidentals_roles_preserved':True,'sealed_first_result_still':[102,202],'sealed_first_sha256':first['candidate_sha256'],'schema_valid':True,'whole_expressions_layout_certified':False,'general_goal_complete':False}
(OUT/'development-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
