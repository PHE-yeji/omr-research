import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_ordinary_staff_export import apply
from run_checks import schema
from lxml import etree
OUT=ROOT/'round60';p=json.loads((OUT/'page1-staff-plan-v3.json').read_text());target=OUT/'page1-development-v1.musicxml';assert not target.exists();audit=apply(p,p['candidate'],target);schema().assertValid(etree.parse(str(target)));(OUT/'page1-export-v1.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
