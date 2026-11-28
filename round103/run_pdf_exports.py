"""Replay new source-supported cases through every current export stage; evaluation is separate."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from recognize_page import ROOT


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    records = []
    for page in range(1, 7):
        previous = json.loads((ROOT / f'round100/first-pass-v1/page-{page:02}/export/audit.json').read_text(encoding='utf8'))
        rows = json.loads(Path(previous['rows']).read_text(encoding='utf8'))['source_interval_binding']['source_rows']
        target = out / f'page-{page:02}'; target.mkdir()
        # A subprocess per page isolates the historical same-name module imports.
        command = [sys.executable, '-X', 'utf8', str(ROOT / 'round103/export_cached.py'),
                   '--case', str(ROOT / f'round103/source-gated-cases-v1/page-{page:02}'),
                   '--geometry-dir', previous['geometry_dir'], '--rows', rows, '--out', str(target)]
        print(f'START PAGE {page}', flush=True)
        with (target / 'stages.log').open('w', encoding='utf8') as log:
            result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        records.append(dict(page=page, exit_code=result.returncode,
                            candidate=str(target / 'stage101/export/candidate.musicxml'),
                            cached_same_original_geometry_and_ocr=True))
        (out / 'results.json').write_text(json.dumps(records, indent=2), encoding='utf8')
        print(f'PAGE {page} exit {result.returncode}', flush=True)
        if result.returncode:
            raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
