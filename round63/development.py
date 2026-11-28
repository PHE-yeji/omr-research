import json,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round63'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_recovered_chord_clock import plan
from source_recovered_chord_export import apply
from run_checks import schema
from lxml import etree
O=R/'round63';m=json.loads((R/'round62/actual-complete-satie/manifest.json').read_text())
for row in m['pages']:
 page=row['page'];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;candidate=Path(row['candidate_before_document_context']);t=time.time();p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(O/f'page{page}-plan-v6.json').write_text(json.dumps(p,indent=2));print('page',page,'plan seconds',time.time()-t,'proposals',[(q['measure'],q['missing_ids'],q['removed_duplicate_nodes'])for q in p['proposals']],'review',p['review'],flush=True);target=O/f'page{page}-development-v6.musicxml';assert not target.exists();z=apply(p,candidate,target);schema().assertValid(etree.parse(str(target)));(O/f'page{page}-export-v6.json').write_text(json.dumps(z,indent=2));print(json.dumps(z,indent=2),flush=True)





