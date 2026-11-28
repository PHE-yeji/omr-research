import ast,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_physical_role_export import apply
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(p.read_text());getfun=lambda p:[ast.dump(n,include_attributes=False)for n in ast.parse(p.read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef)]
for source,target in [('physical_roles.py','source_physical_role_clock.py'),('source_role_geometry.py','source_physical_role_geometry.py'),('export_roles_final.py','source_physical_role_export.py')]:assert getfun(ROOT/'round31'/source)==getfun(ROOT/'rhythm'/target)
OUT=ROOT/'round31/production-regression-final';OUT.mkdir(exist_ok=True);rows=[];validator=schema()
for shard in [0,1]:
    data=load(ROOT/f'round31/regression-{shard}/results.json');assert data['completed']==data['total']
    for r in data['rows']:
        assert not r.get('error'),r;assert r['byte_identical'],r;folder=OUT/r['case'];folder.mkdir(exist_ok=True);p=load(ROOT/f'round31/regression-{shard}'/r['case']/'plan.json');before=ROOT/'round29/current-replay'/r['case']/'candidate.musicxml';case=Path(p['primary']).parent;a=apply(p,before,case/'source.png',case/'tokens.json',folder/'candidate.musicxml');assert before.read_bytes()==(folder/'candidate.musicxml').read_bytes(),(r['case'],a);validator.assertValid(etree.parse(str(folder/'candidate.musicxml')));rows.append({'case':r['case'],'byte_identical':True,'xsd_valid':True,'already_correct':a.get('already_correct_measures',[]),'withheld':a['withheld']})
assert len(rows)==33;result={'actual_source_plan_inference_pages':33,'production_source_planner_geometry_all_functions_ast_identical_to_frozen_prototypes':True,'final_production_export_replayed':33,'unchanged_pages':33,'rows':rows};(ROOT/'round31/production-regression-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'}))
