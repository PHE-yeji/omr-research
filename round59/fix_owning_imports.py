import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round59';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
names=['source_owned_dot_quarter.py','source_lane_stem_inventory.py','source_dotted_note_reflow.py','source_dotted_note_export.py']
prototype=[{'path':str(OUT/n),'sha256':sha(OUT/n)}for n in names]
(OUT/'prototype-frozen-v3.json').write_text(json.dumps(prototype,indent=2))
old=json.loads((OUT/'stack-integrated-before-owning-import-fix.json').read_text());changed=[Path(r['path']).name for r in old if sha(r['path'])!=r['sha256']];assert changed==['source_dotted_note_reflow.py']
freeze=[{'path':r['path'],'sha256':sha(r['path'])}for r in old];assert len(freeze)==235
sys.path.insert(0,str(ROOT));import run_source_supported
imports={n:str(Path(sys.modules[Path(n).stem].__file__).resolve())for n in names}
assert all(Path(p).parent==ROOT/'experimental'for p in imports.values())
assert all((OUT/n).read_bytes()==(ROOT/'experimental'/n).read_bytes()for n in names)
(OUT/'owning-import-verification.json').write_text(json.dumps({'all_passed':True,'four_new_modules_resolve_to_owning_experimental_directory':imports,'previous_unsealed_runs_intentionally_stopped':True},indent=2))
(OUT/'stack-integrated-frozen.json').write_text(json.dumps(freeze,indent=2));print(imports)
