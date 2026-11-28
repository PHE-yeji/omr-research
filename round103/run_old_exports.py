"""Full-chain replay for changed prior cases and the four exercise/photo controls."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from build_case import build, ROOT

load = lambda p: json.loads(Path(p).read_text(encoding='utf8'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', required=True, type=Path)
    a = p.parse_args(); out = a.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    pages = load(ROOT / 'round99/current-exports32-v1/results.json')['pages']
    records = []
    for row in load(ROOT / 'round103/old-controls32-v1/results.json'):
        if not row['added'] and not row['work'].startswith('new-'):
            continue
        print(f"START {row['work']} {row['page']}", flush=True)
        previous = next(v for v in pages if v['work'] == row['work'] and v['page'] == row['page'])
        audit = load(Path(previous['candidate']).with_name('audit.json'))
        rows = load(audit['rows'])['source_interval_binding']['source_rows']
        dest = out / row['work'] / f"page-{row['page']:02}"; dest.mkdir(parents=True)
        alternate = dest / 'alternate-evidence'; alternate.mkdir()
        # Old alternate detector run read this exact native source; original model
        # files and first predictions remain untouched. Normalize diagnostic filenames.
        original_alternate = Path(row['alternate_case']); source = Path(row['native_case']) / 'source.png'
        assert hashlib.sha256(source.read_bytes()).hexdigest() == row['source_sha256']
        shutil.copy2(source, alternate / 'source.png')
        shutil.copy2(original_alternate / 'layout.json', alternate / 'layout.json')
        shutil.copy2(original_alternate / 'reading.json', alternate / 'source.reading.json')
        geometry = dest / 'geometry-evidence'; geometry.mkdir()
        original_geometry = Path(row['geometry_dir'])
        assert source.read_bytes() == (original_geometry / 'source.png').read_bytes()
        for name in ['segmentation.json', 'systems.json']:
            shutil.copy2(original_geometry / name, geometry / name)
        (geometry / 'geometry-audit.json').write_text(json.dumps(dict(image_sha256=row['source_sha256'],
            historical_same_original_geometry=True, original_geometry=str(original_geometry))), encoding='utf8')
        case = dest / 'recovered-case'; result = build(row['native_case'], alternate, geometry, case)
        export_dir = dest / 'export-stages'; export_dir.mkdir()
        command = [sys.executable, '-X', 'utf8', str(ROOT / 'round103/export_cached.py'),
                   '--case', str(case), '--geometry-dir', str(geometry), '--rows', rows, '--out', str(export_dir)]
        with (dest / 'stages.log').open('w', encoding='utf8') as log:
            process = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        records.append(dict(work=row['work'], page=row['page'], added=len(result['added']),
            exit_code=process.returncode, candidate=str(export_dir / 'stage101/export/candidate.musicxml'),
            original_native_case=row['native_case'], original_stable_export=previous['candidate'],
            cached_same_source_evidence=True))
        (out / 'results.json').write_text(json.dumps(records, indent=2), encoding='utf8')
        print(f"DONE {row['work']} {row['page']} exit {process.returncode}", flush=True)
        if process.returncode: raise SystemExit(process.returncode)


if __name__ == '__main__':
    main()
