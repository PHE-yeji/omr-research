"""Pin current production modules before reusing counterfactual test drivers."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
import sloped_stacks,source_subbeams,shared_up_quarter,partial_group_plan
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files]
(ROOT/'round18/production-controls-frozen.json').write_text(json.dumps(frozen,indent=2))
for script,old,new in [('stack_controls.py','round18/stack-controls','round18/stack-controls-production'),('test_partial_controls.py','round18/partial-controls','round18/partial-controls-production')]:
    source=(ROOT/'round18'/script).read_text().replace("ROOT/'"+old+"'","ROOT/'"+new+"'")
    exec(compile(source,str(ROOT/'round18'/script),'exec'),{'__file__':str(ROOT/'round18'/script),'__name__':'__main__'})
assert all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in frozen)
print(json.dumps({'current_production_source_frozen':True,'files':len(frozen)}))
