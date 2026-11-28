"""Replay all current exports from independently revised cases; no reference inputs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
load = lambda p: json.loads(Path(p).read_text(encoding='utf8'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    records = []
    for row in load(ROOT / 'round104/revised-six-v1/results.json'):
        page = row['page']; audit = load(ROOT / f'round103/full-exports-v1/page-{page:02}/stage101/export/audit.json')
        rows = load(audit['rows'])['source_interval_binding']['source_rows']
        target = out / f'page-{page:02}'; target.mkdir()
        command = [sys.executable, '-X', 'utf8', str(ROOT / 'round103/export_cached.py'),
                   '--case', row['case'], '--geometry-dir', audit['geometry_dir'], '--rows', rows, '--out', str(target)]
        print(f'START PAGE {page}', flush=True)
        with (target / 'stages.log').open('w', encoding='utf8') as log:
            result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        records.append(dict(page=page, exit_code=result.returncode,
            candidate=str(target / 'stage101/export/candidate.musicxml'), same_original_geometry_ocr_reused=True))
        (out / 'results.json').write_text(json.dumps(records, indent=2), encoding='utf8')
        print(f'PAGE {page} exit {result.returncode}', flush=True)
        if result.returncode: raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
