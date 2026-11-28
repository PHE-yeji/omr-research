"""Reusable source-image pipeline including physically proved double tremolos."""
import argparse
import importlib.util
import json
import subprocess
import sys
import types
from pathlib import Path

from source_tremolo_export import prepare, ROOT

spec = importlib.util.spec_from_file_location('page90_renderer_tremolo95', ROOT / 'round90/recognize_page.py')
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def export(case, candidate, geometry, rows, out):
    def reconcile(case, candidate, segmentation, systems, rows):
        root, audit = prepare(case, candidate)
        audit['additions'] = []  # no lyric insertion in this music stage
        return root, audit
    render = types.FunctionType(renderer.export.__code__,
        {**renderer.export.__globals__, 'attach': reconcile}, renderer.export.__name__,
        renderer.export.__defaults__)
    result = render(case, candidate, geometry, rows, out)
    assert not result['missing_imported_clef_definitions']
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--image', type=Path)
    group.add_argument('--from-page-export', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    previous = args.from_page_export
    if args.image:
        first = out / 'all-first-stages'
        subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'round94/recognize_page.py'),
                        '--image', str(args.image.resolve()), '--out', str(first)], check=True)
        previous = first / 'export'
    old = load(previous / 'audit.json')
    audit = export(old['case'], old['candidate'], old['geometry_dir'], old['rows'], out / 'export')
    print(json.dumps({'candidate': audit['candidate'], 'source_tremolo_pairs': len(audit['changes']),
                      'lyric_nodes': audit['lyric_nodes'], 'whole_score_accuracy_verified': False,
                      'playback_tremolo_alternation_verified': False}, ensure_ascii=False))


if __name__ == '__main__':
    main()
