import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round50/export-controls';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round50'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_complete_lane_export import apply
from run_checks import schema
from lxml import etree
base=json.loads((ROOT/'round50/lane-plan-v3.json').read_text());candidate=Path(base['candidate']);positive=OUT/'positive.musicxml';result=apply(base,candidate,positive);assert len(result['changes'])==1;schema().assertValid(etree.parse(str(positive)));records=[{'name':'actual_source_lane_export_schema_and_event_guards','passed':True}]
out=OUT/'again.musicxml';r=apply(base,positive,out);assert not r['changes']and out.read_bytes()==positive.read_bytes();records.append({'name':'idempotent_byte_preserving','passed':True})
mutations=[('missing_note',lambda p:p['rows'].pop()),('wrong_onset',lambda p:p['rows'][0].__setitem__('onset','7')),('wrong_bar_length',lambda p:p.__setitem__('bar_length','3')),('no_complete_lane_proof',lambda p:p.__setitem__('complete_source_lane',False)),('no_all_head_inventory_proof',lambda p:p.__setitem__('all_lane_source_heads_owned',False)),('source_meter_conflict',lambda p:p['source_meter'].__setitem__('numerator',3))]
for name,fn in mutations:
    q=copy.deepcopy(base);fn(q['proposals'][0]);out=OUT/(name+'.musicxml');r=apply(q,candidate,out);assert not r['changes']and out.read_bytes()==candidate.read_bytes(),name;records.append({'name':name,'passed':True})
q=copy.deepcopy(base);q['source_inputs'][0]['sha256']='0'*64
try:apply(q,candidate,OUT/'stale.musicxml')
except AssertionError:records.append({'name':'source_hash_change_rejected','passed':True})
else:raise AssertionError('Stale source accepted')
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))
