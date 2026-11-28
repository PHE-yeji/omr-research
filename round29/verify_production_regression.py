import collections,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from xml_events import analyze
old={r['case']:r for r in json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())};rows=[]
for shard in [0,1]:
    data=json.loads((ROOT/f'round29/production-regression-{shard}/results.json').read_text());assert data['completed']==data['total'];rows+=data['rows']
assert len(rows)==33 and len({r['case']for r in rows})==33;validator=schema();changed=[]
for row in rows:
    assert not row.get('error');before=Path(old[row['case']]['candidate']);after=Path(row['candidate']);validator.assertValid(etree.parse(str(after)));_,aa=analyze(before);_,bb=analyze(after);neutral=lambda ee:[{k:v for k,v in e.items()if k!='octave'}for e in ee];assert neutral(aa)==neutral(bb)
    n=sum(a['octave']!=b['octave']for a,b in zip(aa,bb));assert n==row['applied']
    if n:changed.append({'case':row['case'],'changed_octave_notes':n,'source_reviewed':row['case']=='op53-page-14','non_octave_event_fields_preserved':True,'notation_scopes':json.loads((after.parent/'audit.json').read_text())['closed_source_octave_notation_scopes']})
    else:assert before.read_bytes()==after.read_bytes()
assert len(changed)==1 and changed[0]['case']=='op53-page-14'and changed[0]['changed_octave_notes']==5
result={'production_source_inference_pages':33,'unchanged_pages':32,'source_reviewed_changed_pages':changed,'all33_xsd_valid':True,'all_non_octave_event_fields_preserved':True,'whole_score_accuracy_claimed':False};(ROOT/'round29/production-regression-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
