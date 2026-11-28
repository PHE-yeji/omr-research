"""Use current production readers with the existing actual-image ablations."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
import mask_head_cores,unmeasured_ornaments,held_source_note,cue_beam_evidence,fingering_rows
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py'];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files]
(ROOT/'round19/production-frozen.json').write_text(json.dumps(frozen,indent=2))
for script,old,new in [('mask_core_controls.py','round19/mask-core-controls','round19/mask-core-controls-production'),('ornament_controls.py','round19/ornament-controls','round19/ornament-controls-production')]:
    source=(ROOT/'round19'/script).read_text().replace("ROOT/'"+old+"'","ROOT/'"+new+"'")
    exec(compile(source,str(ROOT/'round19'/script),'exec'),{'__file__':str(ROOT/'round19'/script),'__name__':'__main__'})
assert all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in frozen)
print(json.dumps({'current_production_code_frozen':True}))
