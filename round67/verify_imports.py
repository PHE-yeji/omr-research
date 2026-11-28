import importlib
import json
import sys
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67';sys.path.insert(0,str(R));import run_source_supported
p=Path(importlib.import_module('source_verified_tie_order').__file__).resolve();assert p.parent==R/'experimental';(O/'owning-import-verification.json').write_text(json.dumps({'all_passed':True,'passed':1,'module':'source_verified_tie_order','loaded_from':str(p)},indent=2));print('Verified owning tie-order module')
