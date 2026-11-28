import json
import sys
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round66';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_complete_retained_pitch import plan
sys.path.insert(0,str(O))
from source_complete_retained_export import apply
from run_checks import schema
from lxml import etree
for row in json.loads((R/'round65/actual-complete-satie/manifest.json').read_text())['pages']:
    case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;candidate=Path(row['candidate_before_document_context']);p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(O/f'page{row["page"]}-plan-v3.json').write_text(json.dumps(p,indent=2));print('page',row['page'],'proposals',[q['measure']for q in p['proposals']],flush=True);target=O/f'page{row["page"]}-development-v3.musicxml';assert not target.exists();z=apply(p,candidate,target);schema().assertValid(etree.parse(str(target)));(O/f'page{row["page"]}-export-v3.json').write_text(json.dumps(z,indent=2));print(json.dumps(z,indent=2),flush=True)

