import ast,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_numbered_clock import apply
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(p.read_text());getplan=lambda p:next(n for n in ast.parse(p.read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef)and n.name=='plan')
assert ast.dump(getplan(ROOT/'round30/numbered_clock.py'),include_attributes=False)==ast.dump(getplan(ROOT/'rhythm/source_numbered_clock.py'),include_attributes=False)
OUT=ROOT/'round30/production-replay';OUT.mkdir(exist_ok=True);rows=[];validator=schema()
for shard in [0,1]:
    result=load(ROOT/f'round30/regression-{shard}/results.json');assert result['completed']==result['total']
    assert hashlib.sha256((ROOT/'round30/numbered_clock.py').read_bytes()).hexdigest()==result['prototype_sha256']
    for record in result['rows']:
        name=record['case'];source=ROOT/f'round30/regression-{shard}'/name
        if record.get('error'):
            source=ROOT/'round30/regression-recovered'/name;recovery=load(source/'result.json');assert recovery['source_image_sha256_verified']
        p=load(source/'plan.json');before=ROOT/'round29/current-replay'/name/'candidate.musicxml';folder=OUT/name;folder.mkdir(exist_ok=True);after=folder/'candidate.musicxml';a=apply(p,before,after);validator.assertValid(etree.parse(str(after)));same=before.read_bytes()==after.read_bytes();rows.append({'case':name,'proposals':len(p['proposals']),'changes':a['changes'],'withheld':a['withheld'],'already_correct_measures':a['already_correct_measures'],'byte_identical':same,'xsd_valid':True,'plan':str(source/'plan.json')});assert same,(name,a)
assert len(rows)==33
result={'actual_source_inference_pages':33,'production_source_plan_function_ast_identical_to_frozen_inference':True,'production_output_replay_pages':33,'byte_identical_pages':33,'two_missing_geometry_paths_recovered_from_same_sha256_source_images':True,'whole_score_accuracy_claimed':False,'rows':rows};(ROOT/'round30/regression-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'}))
