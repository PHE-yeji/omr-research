import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round53'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_stem_chord_export import apply
from run_checks import schema
from lxml import etree
plan=json.loads((ROOT/'round53/stem-chord-plan-v2.json').read_text());target=ROOT/'round53/page1-chord-development-stage.musicxml';r=apply(plan,Path(plan['candidate']),target);(ROOT/'round53/chord-export-v2.json').write_text(json.dumps(r,indent=2));schema().assertValid(etree.parse(str(target)));print(json.dumps(r,indent=2))

