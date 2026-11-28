"""Experimental fresh-image chain: preserve native reading, append source-supported heads."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def export_stages(case, geometry, out, rows=None):
    previous = None
    records = []
    for version in [89, 90, 93, 94, 95, 96, 97, 98, 99, 101]:
        arguments = ['--case', str(case), '--geometry-dir', str(geometry)] if previous is None else [
            '--from-page-export', str(previous)]
        if previous is None and rows is not None:
            arguments.extend(['--rows', str(rows)])
        target = out / f'stage{version}'
        command = [sys.executable, '-X', 'utf8', str(ROOT / f'round{version}/recognize_page.py'),
                   *arguments, '--out', str(target)]
        subprocess.run(command, cwd=ROOT, check=True)
        records.append(dict(stage=version, exit_code=0))
        previous = target / ('export/score' if version == 98 else 'export')
        (out / 'completed-export-stages.json').write_text(json.dumps(records, indent=2), encoding='utf8')
    return previous / 'candidate.musicxml'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', required=True, type=Path)
    parser.add_argument('--factor', required=True, type=float)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / 'round102'))
    from scale_workflow import trial_size
    trial_size(2080, args.factor)
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    native = out / 'native-first-prediction'; alternate = out / 'alternate-first-prediction'
    geometry = out / 'independent-geometry'; recovered = out / 'recovered-first-prediction'
    commands = [
        ('round86/read_image.py', ['--image', str(args.image.resolve()), '--out', str(native)]),
        ('round102/read_scale.py', ['--native-case', str(native), '--factor', str(args.factor), '--out', str(alternate)]),
        ('round89/extract_geometry.py', ['--image', str(native / 'source.png'), '--out', str(geometry)]),
        ('round103/build_case.py', ['--native-case', str(native), '--alternate-case', str(alternate),
                                  '--geometry-dir', str(geometry), '--out', str(recovered)]),
    ]
    for script, arguments in commands:
        print('START ' + script, flush=True)
        subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / script), *arguments], cwd=ROOT, check=True)
    candidate = export_stages(recovered, geometry, out)
    print(json.dumps(dict(candidate=str(candidate), experimental=True, native_tokens_preserved=True,
                          default_changed=False, whole_score_accuracy_verified=False)))


if __name__ == '__main__':
    main()
