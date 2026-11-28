import importlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round60';sys.path.insert(0,str(ROOT));import run_source_supported
proto=json.loads((OUT/'prototype-frozen-v2.json').read_text());rows=[]
for r in proto:
    name=Path(r['path']).stem;module=importlib.import_module(name);path=Path(module.__file__).resolve();rows.append({'module':name,'loaded_from':str(path),'owning_directory':path.parent==ROOT/'experimental'})
assert len(rows)==14 and all(r['owning_directory']for r in rows)
(OUT/'owning-import-verification.json').write_text(json.dumps({'all_passed':True,'passed':14,'rows':rows},indent=2));print('all14owning module imports verified')
