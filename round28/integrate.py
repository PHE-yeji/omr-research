import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];assert json.loads((ROOT/'round28/controls/results.json').read_text())['all_passed'];OUT=ROOT/'round28/before-integration';OUT.mkdir(exist_ok=True);frozen=json.loads((ROOT/'round27/production-frozen.json').read_text());assert len(frozen)==70
for r in frozen:assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
(OUT/'freeze-check.json').write_text(json.dumps({'all70_round27_files_unchanged':True},indent=2));shutil.copy2(ROOT/'run_free_cadenza.py',OUT/'run_free_cadenza.py')
for name in ['source_arpeggio.py','source_arpeggio_wave.py']:shutil.copy2(ROOT/'round28'/name,ROOT/'rhythm'/name)
print('Verified previous70 files and integrated source arpeggio readers')
