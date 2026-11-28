import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round57'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_grace_chord_clock import plan
from source_grace_chord_export import apply
from run_checks import schema
from lxml import etree
for page in [1,2]:
    p=json.loads((ROOT/f'round57/page{page}-body-plan-v5.json').read_text());target=ROOT/f'round57/page{page}-development-v2.musicxml';assert not target.exists();r=apply(p,Path(p['candidate']),target);schema().assertValid(etree.parse(str(target)));(ROOT/f'round57/page{page}-export-v2.json').write_text(json.dumps(r,indent=2));print(json.dumps({'page':page,'audit':r},indent=2),flush=True)
