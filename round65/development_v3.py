import json,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round65'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_symbol_owned_chord_clock_v3 import plan
from source_symbol_owned_chord_export_v3 import apply
from run_checks import schema
from lxml import etree
O=R/'round65';manifest=json.loads((R/'round64/actual-complete-satie/manifest.json').read_text())
for row in manifest['pages']:
 case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;candidate=Path(row['candidate_before_document_context']);t=time.time();p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(O/f'page{row["page"]}-plan-v3.json').write_text(json.dumps(p,indent=2));print('page',row['page'],'seconds',time.time()-t,'proposals',[(q['measure'],q['missing_ids'])for q in p['proposals']],flush=True);target=O/f'page{row["page"]}-development-v3.musicxml';assert not target.exists();z=apply(p,candidate,target);schema().assertValid(etree.parse(str(target)));(O/f'page{row["page"]}-export-v3.json').write_text(json.dumps(z,indent=2));print(json.dumps(z,indent=2),flush=True)
