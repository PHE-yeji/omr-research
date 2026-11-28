"""Run the unchanged whole-PDF entrypoint, then seal success or failure."""
import datetime
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / 'round71/unseen-prelude-op28-4'
source = json.loads((CASE / 'source.json').read_text(encoding='utf-8'))
frozen = json.loads((CASE / 'frozen-before-acquisition.json').read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert all(sha(r['path']) == r['sha256'] for r in frozen)
out = CASE / 'first-whole-pdf'
assert not out.exists()
cmd = [sys.executable, '-X', 'utf8', str(ROOT / 'round70/run_source_supported_v3.py'),
       '--pdf', source['pdf'], '--out', str(out)]
start = datetime.datetime.now().isoformat()
(CASE / 'first-command.json').write_text(json.dumps(cmd, indent=2))
with (CASE / 'first-run.log').open('w', encoding='utf-8') as log:
    run = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)
assert all(sha(r['path']) == r['sha256'] for r in frozen)
files = [CASE / 'source.json', CASE / 'first-command.json', CASE / 'first-run.log',
         CASE / 'frozen-before-acquisition.json'] + sorted(p for p in out.rglob('*') if p.is_file())
seal = {'started_local': start, 'sealed_local': datetime.datetime.now().isoformat(),
        'exit_code': run.returncode, 'run_completed': run.returncode == 0,
        'reference_not_downloaded_before_seal': not any(CASE.glob('*.mxl')) and not any(CASE.glob('*reference*.musicxml')),
        'all289_inputs_unchanged': True, 'cached_predictions_used': False,
        'files': [{'path': str(p), 'sha256': sha(p)} for p in files],
        'candidate': str(out / 'candidate.musicxml') if (out / 'candidate.musicxml').exists() else None,
        'accuracy_not_yet_evaluated': True, 'general_goal_complete': False}
assert seal['reference_not_downloaded_before_seal']
(CASE / 'first-run-seal.json').write_text(json.dumps(seal, indent=2))
print(json.dumps({k:v for k,v in seal.items() if k != 'files'}, indent=2), flush=True)
sys.exit(run.returncode)
