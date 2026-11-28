"""Verify equivalent production inference code and replay all frozen old plans."""
import hashlib,json,sys
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_anchor_clock import apply
from run_checks import schema
prototype=(ROOT/'round27/anchor_source_clock.py').read_text(encoding='utf-8').replace('from grace_slash import','from source_grace_slash import');assert prototype==(ROOT/'rhythm/source_anchor_clock.py').read_text(encoding='utf-8')
assert (ROOT/'round27/grace_slash.py').read_bytes()==(ROOT/'rhythm/source_grace_slash.py').read_bytes()
old={r['case']:r for r in json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())};records=json.loads((ROOT/'round27/old-regression/results.json').read_text());assert records['completed']==33;validator=schema();OUT=ROOT/'round27/production-plan-replay';OUT.mkdir(exist_ok=True);rows=[]
for r in records['rows']:
    assert not r.get('error')and r['proposals']==r['applied']==0 and r['byte_identical'];folder=OUT/r['case'];folder.mkdir(exist_ok=True);p=json.loads((ROOT/'round27/old-regression'/r['case']/'plan.json').read_text());target=folder/'candidate.musicxml';audit=apply(p,Path(old[r['case']]['candidate']),target);assert not audit['changes'];assert target.read_bytes()==Path(r['candidate']).read_bytes();validator.assertValid(etree.parse(str(target)));rows.append({'case':r['case'],'inference_source_run':'prototype with same production implementation','production_plan_replayed':True,'byte_identical':True,'xsd_valid':True})
result={'same_inference_implementation_after_import_rename':True,'same_slash_reader_bytes':True,'source_inference_pages':33,'production_plan_replay_pages':33,'all_unchanged':True,'rows':rows,'second_production_inference33_not_claimed':True,'production_full_entrypoints_separately_required':True};(ROOT/'round27/production-reuse-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2))
