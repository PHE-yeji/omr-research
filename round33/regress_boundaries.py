import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round33/regression';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'round33'),str(ROOT/'round9')]
from xml_boundaries import apply
from run_checks import schema
from lxml import etree
records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text());rows=[];validator=schema()
for r in records:
    source=Path(r['candidate']);target=OUT/(r['case']+'.musicxml');audit=apply(source,target,homr_forward_repeat_convention=True);validator.assertValid(etree.parse(str(target)));again=OUT/(r['case']+'-again.musicxml');idem=apply(target,again,homr_forward_repeat_convention=True);assert target.read_bytes()==again.read_bytes()and not idem['changes']
    row={'case':r['case'],'candidate':str(target),'changes':audit['changes'],'withheld':audit['withheld'],'bytes_unchanged':target.read_bytes()==source.read_bytes(),'events_preserved':audit['all_note_rest_events_preserved_modulo_proven_empty_measure_map'],'schema_valid':True,'idempotent':True};rows.append(row);print(json.dumps({k:v for k,v in row.items()if k not in ['candidate','withheld']}),flush=True)
result={'completed':len(rows),'total':33,'unchanged':sum(r['bytes_unchanged']for r in rows),'all_events_preserved':all(r['events_preserved']for r in rows),'all_schema_valid':True,'all_idempotent':True,'whole_page_note_accuracy_certified':False,'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'}))
