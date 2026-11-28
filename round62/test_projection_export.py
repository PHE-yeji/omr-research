import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round62'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_document_volta_export import run
from source_document_volta import plan
from source_document_ties import sha
from source_counterstem_export import semantic
from run_checks import schema
from lxml import etree
O=R/'round62/page-projection-controls-v1';O.mkdir(exist_ok=False);base=json.loads((R/'round62/satie-plan-v1.json').read_text());pages=base['pages'];before=[sha(q['candidate'])for q in pages];z=run(pages,O/'positive');assert len(z['audit']['changes'])==1
assert z['pages'][0]==pages[0]and z['pages'][1]['candidate']!=pages[1]['candidate']
for row in z['pages']:schema().assertValid(etree.parse(row['candidate']))
root=ET.parse(z['pages'][0]['candidate']).getroot();root.find('part')[:]=[];mi=0
for row in z['pages']:
 for m in ET.parse(row['candidate']).findall('part/measure'):
  mi+=1;n=copy.deepcopy(m);n.set('number',str(mi));root.find('part').append(n)
assert semantic(root)==semantic(ET.parse(R/'round62/satie-development-v1.musicxml').getroot())
candidate=O/'assembled.musicxml';ET.ElementTree(root).write(candidate,encoding='utf-8',xml_declaration=True);q=plan(z['pages'],candidate);assert not q['proposals']
again=run(z['pages'],O/'fresh-run');assert not again['audit']['changes']and again['pages']==z['pages']
assert before==[sha(q['candidate'])for q in pages]
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':6,'records':['exact_whole_document_positive','only_owning_page_changed','projected_pages_schema_valid','projected_document_exactly_equals_verified_export','fresh_plan_and_run_idempotent_no_changes','all_original_pages_unchanged']},indent=2));print('passed6')
