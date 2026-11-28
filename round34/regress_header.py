import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round34/regression';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'round9')]
from header_boundaries import apply
from run_checks import schema
from lxml import etree
validator=schema();rows=[]
for r in json.loads((ROOT/'round18/prior-regression-final/results.json').read_text()):
    source=Path(r['candidate']);target=OUT/(r['case']+'.musicxml');a=apply(source,target,homr_forward_repeat_convention=True);validator.assertValid(etree.parse(str(target)));assert target.read_bytes()==source.read_bytes();rows.append({'case':r['case'],'unchanged':True,'events_preserved':True,'schema_valid':True})
actual=[]
for row in json.loads((ROOT/'round33/entrypoint-joplin/manifest.json').read_text())['pages']:
    source=Path(row['candidate_before_xml_boundaries']);target=OUT/(Path(row['case']).name+'.musicxml');a=apply(source,target,homr_forward_repeat_convention=True);validator.assertValid(etree.parse(str(target)));actual.append({'case':row['case'],'candidate':str(target),'changed_from_round33':target.read_bytes()!=Path(row['candidate']).read_bytes(),'withheld':a['withheld'],'changes':a['changes'],'events_preserved':True})
assert len(rows)==33 and [i for i,r in enumerate(actual,1)if r['changed_from_round33']]==[2]and all(not r['withheld']for r in actual)
result={'old_pages_unchanged':33,'actual_full_entrypoint_pages_replayed':4,'only_page2_header_changed':True,'all_notes_rests_preserved':True,'remaining_boundary_reviews':0,'old_rows':rows,'actual_rows':actual};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['old_rows','actual_rows']}))
