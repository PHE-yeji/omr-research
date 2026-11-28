import importlib
import json
import sys
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round66';sys.path.insert(0,str(R));import run_source_supported
rows=[]
for q in json.loads((O/'prototype-frozen.json').read_text()):
 name=Path(q['path']).stem;p=Path(importlib.import_module(name).__file__).resolve();rows.append({'module':name,'loaded_from':str(p),'owning_directory':p.parent==R/'experimental'})
assert len(rows)==6 and all(q['owning_directory']for q in rows)
(O/'owning-import-verification.json').write_text(json.dumps({'all_passed':True,'passed':6,'rows':rows},indent=2));print('all6owningimportsverified')
