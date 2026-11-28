import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from xml_events import analyze
from lxml import etree
OUT=ROOT/'round31';UN=ROOT/'round29/unseen-op55no2';candidate=OUT/'op55-development.musicxml';before=ROOT/'round30/entrypoints/op55-on/page-05/source.candidate.musicxml';schema().assertValid(etree.parse(str(candidate)));expected=json.loads((UN/'reference-events.json').read_text());old=analyze(before)[1];events=analyze(candidate)[1];fields=['measure_index','staff','onset','duration','rest','grace','step','alter','octave','type','actual_notes','normal_notes'];counter=lambda ee:collections.Counter(tuple(n[k]for k in fields)for n in ee if not n['rest']);prefix=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').split('rows=[]\nfor mi')[0];ns={'__file__':str(ROOT/'round20/verify_native_page.py')};exec(compile(prefix,'native-helper.py','exec'),ns);rows=[]
old_excerpt=ns['excerpt']
def merged_excerpt(path,mi,no_grace):
    root=ET.fromstring(old_excerpt(path,mi,no_grace));m=root.find('part/measure');attrs=m.findall('attributes');context={}
    for a in attrs:
        for c in a:context[c.tag,c.get('number','')]=copy.deepcopy(c)
        m.remove(a)
    order={tag:i for i,tag in enumerate(['divisions','key','time','staves','part-symbol','instruments','clef','staff-details','transpose','directive','measure-style'])};a=ET.Element('attributes');a.extend(sorted(context.values(),key=lambda c:order.get(c.tag,999)));m.insert(0,a);return ET.tostring(root,encoding='unicode')
ns['excerpt']=merged_excerpt
for mi in range(1,11):
    ee=[e for e in expected if e['measure_index']==mi];oo=[e for e in events if e['measure_index']==mi];bb=[e for e in old if e['measure_index']==mi];ref,rg=ns['read'](ns['excerpt'](UN/'evaluation-only-last-page.musicxml',mi,False));obs,og=ns['read'](ns['excerpt'](candidate,mi,False));rows.append({'source_label':mi+57,'expected':sum(counter(ee).values()),'observed':sum(counter(oo).values()),'strict_matches':sum((counter(ee)&counter(oo)).values()),'native_matches':sum((ref&obs).values()),'complete':ref==obs and rg==og,'all_events_unchanged':oo==bb})
assert all(r['all_events_unchanged']for i,r in enumerate(rows,1)if i not in [2,3,4])
frozen=json.loads((UN/'first-inference-frozen-result.json').read_text());assert hashlib.sha256(Path(frozen['candidate']).read_bytes()).hexdigest()==frozen['candidate_sha256']
result={'post_reference_development_not_blind':True,'schema_valid':True,'strict_matches':sum(r['strict_matches']for r in rows),'independent_matches':sum(r['native_matches']for r in rows),'expected':202,'observed':sum(r['observed']for r in rows),'complete_bars':sum(r['complete']for r in rows),'rows':rows,'other7_measures_events_unchanged':True,'sealed_first_still':[102,202],'general_goal_complete':False};(OUT/'xml-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
