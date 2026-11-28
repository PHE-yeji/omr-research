"""Preserve six independent first-pass page recognitions and all failure logs."""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'round100'

def main():
    records = []
    for page in range(1, 7):
        target = OUT / 'first-pass-v1' / f'page-{page:02}'
        assert not target.exists(), target
        command = [sys.executable, '-X', 'utf8', str(ROOT / 'round99/recognize_page.py'),
                   '--image', str(OUT / 'pages' / f'page-{page:02}' / 'source.png'),
                   '--out', str(target)]
        started = time.time()
        print(f'PAGE {page} START', flush=True)
        with (OUT / f'page-{page:02}-first-pass-v1.log').open('w', encoding='utf-8') as log:
            result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        record = dict(page=page, command=command, exit_code=result.returncode,
                      elapsed_seconds=round(time.time()-started, 2),
                      candidate=str(target / 'export/candidate.musicxml'),
                      candidate_exists=(target / 'export/candidate.musicxml').is_file())
        records.append(record)
        (OUT / 'first-pass-results-v1.json').write_text(
            json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(record, ensure_ascii=False), flush=True)

if __name__ == '__main__':
    main()
