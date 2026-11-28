import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round26/before-integration';OUT.mkdir(exist_ok=True)
rows=json.loads((ROOT/'round25/production-frozen.json').read_text());assert len(rows)==66
for r in rows:assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
(OUT/'freeze-check.json').write_text(json.dumps({'all_66_round25_files_unchanged':True},indent=2));shutil.copy2(ROOT/'run_free_cadenza.py',OUT/'run_free_cadenza.py');shutil.copy2(ROOT/'rhythm/source_flag_values.py',OUT/'source_flag_values.py')
shutil.copy2(ROOT/'round26/flag_values.py',ROOT/'rhythm/source_flag_values.py');shutil.copy2(ROOT/'round26/source_rest_values.py',ROOT/'rhythm/source_rest_values.py')
source=(ROOT/'round26/polyphonic_source_clock.py').read_text(encoding='utf-8').replace('from flag_values import','from source_flag_values import');(ROOT/'rhythm/source_polyphonic_clock.py').write_text(source,encoding='utf-8')
print('Verified all66 unchanged; integrated rest/flag/polyphonic source readers')
