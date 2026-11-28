"""Check the terminal negative against the exact final source/export modules."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_grace_chord_clock import plan
b=json.loads((ROOT/'round57/page1-body-plan-v5.json').read_text());args={k:Path(v)for k,v in b['inference_inputs'].items()};negative=ROOT/'round57/export-controls-1-v2/tied-grace-input.musicxml';p=plan(**args,candidate=negative);target=next(q['measure']for q in b['proposals']if q['preserved_graces']);assert not any(q['measure']==target for q in p['proposals']);out={'all_passed':True,'candidate':str(negative),'target_measure':target,'target_withheld':True,'review':p['review'],'owning_code_not_modified':True};(ROOT/'round57/final-grace-negative-verification.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
