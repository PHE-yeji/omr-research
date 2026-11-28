import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];assert json.loads((ROOT/'round29/controls/results.json').read_text())['all_passed'];old=json.loads((ROOT/'round28/production-frozen.json').read_text());assert len(old)==72
for r in old:assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
OUT=ROOT/'round29/before-integration';OUT.mkdir(exist_ok=True);(OUT/'freeze-check.json').write_text(json.dumps({'all72_round28_files_unchanged':True},indent=2));shutil.copy2(ROOT/'run_free_cadenza.py',OUT/'run_free_cadenza.py')
source=(ROOT/'round29/closed_octave_transfer.py').read_text(encoding='utf-8').replace('from beam_corner_evidence import','from source_beam_corner_evidence import');(ROOT/'rhythm/source_closed_octave_transfer.py').write_text(source,encoding='utf-8');shutil.copy2(ROOT/'round29/beam_corner_evidence.py',ROOT/'rhythm/source_beam_corner_evidence.py');print('Integrated source-closed-octave transaction transfer; previous72 unchanged')
