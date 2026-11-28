import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round25/before-integration';OUT.mkdir(exist_ok=True)
rows=json.loads((ROOT/'round24/production-frozen.json').read_text());assert len(rows)==65
for r in rows:assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
(OUT/'freeze-check.json').write_text(json.dumps({'all_65_round24_files_unchanged':True},indent=2))
shutil.copy2(ROOT/'run_free_cadenza.py',OUT/'run_free_cadenza.py')
shutil.copy2(ROOT/'round25/independent_stem_roles.py',ROOT/'rhythm/source_independent_stem_roles.py')
print('Verified all65 unchanged; copied new independent stem-role reader')
