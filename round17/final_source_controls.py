"""Run image controls against current production modules, not old prototypes."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files]
(ROOT/'round17/final-controls-frozen.json').write_text(json.dumps(frozen,indent=2))
# Pin imports before evaluating the independent test driver. Its stale
# baseline graph is deliberately retained so erased ink cannot be hidden
# by removing detector hypotheses or changing model tokens.
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
import tuplet_numbers,parallel_source_tuplets
driver=(ROOT/'round17/parallel_controls.py').read_text().replace("ROOT/'round17/parallel-controls'","ROOT/'round17/parallel-controls-final'")
exec(compile(driver,str(ROOT/'round17/parallel_controls.py'),'exec'),{'__file__':str(ROOT/'round17/parallel_controls.py'),'__name__':'__main__'})
driver=(ROOT/'round17/fingering_controls.py').read_text().replace('from fingering_probe import read','from fingering_competitor import read').replace("ROOT/'round17/fingering-controls'","ROOT/'round17/fingering-controls-final'")
exec(compile(driver,str(ROOT/'round17/fingering_controls.py'),'exec'),{'__file__':str(ROOT/'round17/fingering_controls.py'),'__name__':'__main__'})
assert all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in frozen)
print(json.dumps({'current_production_source_unchanged':True,'source_files':len(frozen)}))
