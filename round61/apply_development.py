import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round61'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_joint_staff_clock import plan
from source_joint_staff_export import apply
from run_checks import schema
from lxml import etree
OUT=ROOT/'round61';old=json.loads((OUT/'page1-joint-plan-v1.json').read_text());t=time.time();p=plan(**{k:Path(v)for k,v in old['inference_inputs'].items()},candidate=old['candidate']);(OUT/'page1-joint-plan-v2.json').write_text(json.dumps(p,indent=2));print('plan seconds',time.time()-t,flush=True);target=OUT/'page1-development-v1.musicxml';assert not target.exists();a=apply(p,p['candidate'],target);schema().assertValid(etree.parse(str(target)));(OUT/'page1-export-v1.json').write_text(json.dumps(a,indent=2));print(json.dumps(a,indent=2))
