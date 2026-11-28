"""Integrate verified source anchor clock while preserving previous evidence."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ctrl=json.loads((ROOT/'round27/clock-controls/results.json').read_text());assert ctrl['all_passed']
reg=json.loads((ROOT/'round27/old-regression/results.json').read_text());assert reg['completed']==reg['total']==33 and not any(r.get('error')or r.get('proposals')for r in reg['rows'])
OUT=ROOT/'round27/before-integration';OUT.mkdir(exist_ok=True);old=json.loads((ROOT/'round26/production-frozen.json').read_text());assert len(old)==68
for r in old:assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
(OUT/'freeze-check.json').write_text(json.dumps({'all_68_round26_files_unchanged':True},indent=2));shutil.copy2(ROOT/'run_free_cadenza.py',OUT/'run_free_cadenza.py')
source=(ROOT/'round27/anchor_source_clock.py').read_text(encoding='utf-8').replace('from grace_slash import','from source_grace_slash import');(ROOT/'rhythm/source_anchor_clock.py').write_text(source,encoding='utf-8');shutil.copy2(ROOT/'round27/grace_slash.py',ROOT/'rhythm/source_grace_slash.py');print('Integrated independent-column clock and source slash reader')
