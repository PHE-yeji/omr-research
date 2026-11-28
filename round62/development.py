import json,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round62'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_document_volta import plan
from source_document_volta_export import apply
from run_checks import schema
from lxml import etree
O=R/'round62';m=json.loads((R/'round61/new-work-satie/first-inference/manifest.json').read_text());pages=[{k:q[k]for k in ['page','case','candidate','xml_boundary_measure_map']}for q in m['pages']];t=time.time();p=plan(pages,m['candidate']);(O/'satie-plan-v1.json').write_text(json.dumps(p,indent=2));print('plan',time.time()-t,[(q['start_measure'],q['end_measure'])for q in p['proposals']],p['review'],flush=True);target=O/'satie-development-v1.musicxml';assert not target.exists();z=apply(p,m['candidate'],target);schema().assertValid(etree.parse(str(target)));(O/'satie-export-v1.json').write_text(json.dumps(z,indent=2));print(json.dumps(z,indent=2))
