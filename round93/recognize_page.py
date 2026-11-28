"""Preserve initial predictions and verify complete original lyric glyphs."""
import argparse
import importlib.util
import json
import subprocess
import sys
import types
from pathlib import Path

from glyph_scope_lyrics import attach, ROOT

spec = importlib.util.spec_from_file_location('render_page90_scope93', ROOT / 'round90/recognize_page.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def export(case, candidate, geometry_dir, rows, out):
    namespace = {**prior.export.__globals__, 'attach': attach}
    private = types.FunctionType(prior.export.__code__, namespace,
                                 prior.export.__name__, prior.export.__defaults__)
    result = private(case, candidate, geometry_dir, rows, out)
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
        stages = out / 'all-first-stages'
        subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'round90/recognize_page.py'),
                        '--image', str(args.image.resolve()), '--out', str(stages)], check=True)
        previous = stages / 'export'
    audit = json.loads((previous / 'audit.json').read_text(encoding='utf-8'))
    result = export(audit['case'], audit['candidate'], audit['geometry_dir'], audit['rows'], out / 'export')
    print(json.dumps({'candidate': result['candidate'], 'new_lyrics': len(result['additions']),
                      'schema_valid': result['schema_valid'],
                      'full_lyric_accuracy_verified': False,
                      'whole_score_accuracy_verified': False}, ensure_ascii=False))


if __name__ == '__main__':
    main()
