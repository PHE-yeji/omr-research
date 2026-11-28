import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_multirole_export import apply
from run_checks import schema
from lxml import etree
for page in [1,2]:
    p=json.loads((ROOT/f'round58/page{page}-role-plan-v18.json').read_text());target=ROOT/f'round58/page{page}-development-v5.musicxml';assert not target.exists();audit=apply(p,Path(p['candidate']),target);schema().assertValid(etree.parse(str(target)));(ROOT/f'round58/page{page}-export-v5.json').write_text(json.dumps(audit,indent=2));print(json.dumps({'page':page,'audit':audit},indent=2),flush=True)
