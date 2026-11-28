import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round55'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_missing_body_export import apply
from run_checks import schema
from lxml import etree
for page in [1,2]:
    p=json.loads((ROOT/f'round55/page{page}-missing-plan-v6.json').read_text());target=ROOT/f'round55/page{page}-missing-development.musicxml';r=apply(p,Path(p['candidate']),target);schema().assertValid(etree.parse(str(target)));(ROOT/f'round55/page{page}-missing-export-v6.json').write_text(json.dumps(r,indent=2));print(json.dumps({'page':page,'audit':r},indent=2),flush=True)

