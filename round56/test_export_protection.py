import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round56'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_body_clock import plan
from source_body_clock_export import apply,semantic
OUT=ROOT/'round56/export-protection-v3';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round56/page1-clock-plan-v5.json').read_text());candidate=Path(base['candidate']);records=[]
q=copy.deepcopy(base);next(p for p in q['proposals']if p['measure']==6)['source_full_beam_groups'][0]['supported_digit_exclusion']['excluded']=False
target=OUT/'forged-numeral.musicxml';r=apply(q,candidate,target);records.append({'name':'forged_numeral_exclusion_refused','passed':not r['changes']and target.read_bytes()==candidate.read_bytes()})
for kind in ['forward','backup']:
    tree=ET.parse(candidate);m=tree.findall('part/measure')[5];movement=m.find(kind);assert movement is not None
    movement.set('id','keep-original-movement');path=OUT/(kind+'-metadata-input.musicxml');tree.write(path,encoding='utf-8',xml_declaration=True)
    args={k:Path(v)for k,v in base['inference_inputs'].items()};p=plan(**args,candidate=path);assert {q['measure']for q in p['proposals']}=={6,10}
    target=OUT/(kind+'-metadata.musicxml');r=apply(p,path,target)
    records.append({'name':kind+'_metadata_prevents_target_rewrite','passed':all(q['measure']!=6 for q in r['changes'])and semantic(m)==semantic(ET.parse(target).findall('part/measure')[5])})
    (OUT/'progress.json').write_text(json.dumps(records,indent=2))
assert all(r['passed']for r in records),records
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2));print(json.dumps(records))
