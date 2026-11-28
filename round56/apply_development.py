import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round56'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_body_clock_export import apply
from run_checks import schema
from lxml import etree
for page in [1,2]:
    p=json.loads((ROOT/f'round56/page{page}-clock-plan-v5.json').read_text());target=ROOT/f'round56/page{page}-body-clock-development-v2.musicxml';r=apply(p,Path(p['candidate']),target);schema().assertValid(etree.parse(str(target)));(ROOT/f'round56/page{page}-clock-export-v5.json').write_text(json.dumps(r,indent=2));print(json.dumps({'page':page,'audit':r},indent=2),flush=True)
