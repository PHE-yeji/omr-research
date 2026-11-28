import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round54'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_document_ties_export import apply
from run_checks import schema
from lxml import etree
p=json.loads((ROOT/'round54/document-tie-plan-v3.json').read_text());target=ROOT/'round54/source-tied-development.musicxml';result=apply(p,Path(p['candidate']),target);schema().assertValid(etree.parse(str(target)));(ROOT/'round54/document-tie-export-v3.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

