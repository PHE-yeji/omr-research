"""Original image page recognition plus separately scored uncompressed OCR."""
import argparse
import importlib.util
import json
import subprocess
import sys
import types
from pathlib import Path

from supported_row_lyrics import attach, ROOT
from uncompressed_rows import extract, load

spec = importlib.util.spec_from_file_location('page90_renderer_extra94', ROOT / 'round90/recognize_page.py')
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)


def export(case, candidate, geometry, rows, evidence, out):
    evidence = load(evidence) if isinstance(evidence, (str, Path)) else evidence

    def supported(case, candidate, segmentation, systems, rows):
        return attach(case, candidate, segmentation, systems, rows, evidence)

    private = types.FunctionType(renderer.export.__code__,
        {**renderer.export.__globals__, 'attach': supported}, renderer.export.__name__,
        renderer.export.__defaults__)
    result = private(case, candidate, geometry, rows, out)
    assert not result['missing_imported_clef_definitions']
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--image', type=Path)
    choice.add_argument('--from-page-export', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    previous = args.from_page_export
    if args.image:
        first = out / 'all-first-stages'
        subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'round93/recognize_page.py'),
                        '--image', str(args.image.resolve()), '--out', str(first)], check=True)
        previous = first / 'export'
    audit = load(previous / 'audit.json')
    evidence = extract(audit['rows'], out / 'uncompressed-ocr')
    result = export(audit['case'], audit['candidate'], audit['geometry_dir'],
                    audit['rows'], evidence, out / 'export')
    print(json.dumps({'candidate': result['candidate'], 'new_lyrics': len(result['additions']),
                      'whole_score_accuracy_verified': False}, ensure_ascii=False))


if __name__ == '__main__':
    main()
