"""Local page recognition including source-proved parenthesized lyric onsets.

Complete text, rhythm, voices, melisma spans, cross-page merging and free
cadenza accuracy remain active work. All raw predictions stay preserved.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as E

import verovio
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round90'), str(ROOT / 'round84'), str(ROOT / 'round9')]
from parenthesized_lyrics import attach, sha
from render_staff_visibility import carry_visibility
from run_checks import schema


def export(case, candidate, geometry_dir, rows, out):
    case, candidate, geometry_dir, rows, out = map(lambda p: Path(p).resolve(),
                                                  [case, candidate, geometry_dir, rows, out])
    out.mkdir(parents=True, exist_ok=False)
    root, audit = attach(case, candidate, geometry_dir / 'segmentation.json', geometry_dir / 'systems.json', rows)
    target = out / 'candidate.musicxml'
    E.ElementTree(root).write(target, encoding='utf-8', xml_declaration=True)
    validator = schema()
    assert validator.validate(etree.parse(str(target))), list(validator.error_log)
    tk = verovio.toolkit()
    tk.setOptions({'inputFrom': 'musicxml', 'breaks': 'auto', 'pageWidth': 2100,
                   'pageHeight': 2970, 'scale': 35, 'adjustPageHeight': True,
                   'header': 'none', 'footer': 'none', 'font': 'Leipzig'})
    assert tk.loadFile(str(target))
    mei, visibility = carry_visibility(root, E.fromstring(tk.getMEI()))
    E.register_namespace('', 'http://www.music-encoding.org/ns/mei')
    text = E.tostring(mei, encoding='unicode')
    (out / 'imported.mei').write_text(text, encoding='utf-8')
    if visibility:
        tk.setOptions({'inputFrom': 'mei', 'breaks': 'encoded'})
        assert tk.loadData(text)
    for p in range(1, tk.getPageCount() + 1):
        (out / f'layout-{p:02}.svg').write_text(tk.renderToSVG(p), encoding='utf-8')
    ns = {'m': 'http://www.music-encoding.org/ns/mei'}
    missing = [d.get('n') for d in mei.findall('.//m:staffDef', ns) if d.find('m:clef', ns) is None]
    audit.update(candidate=str(target), candidate_sha256=sha(target), case=str(case),
                 base_candidate=str(candidate), base_candidate_sha256=sha(candidate),
                 geometry_dir=str(geometry_dir), rows=str(rows), schema_valid=True,
                 visibility_transfer=visibility, missing_imported_clef_definitions=missing,
                 import_succeeded=True, lyric_nodes=len(root.findall('.//lyric')),
                 render_log=tk.getLog(), whole_score_accuracy_verified=False)
    (out / 'audit.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding='utf-8')
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path)
    parser.add_argument('--from-page-export', type=Path,
                        help='Current source-only page export directory with audit.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if bool(args.image) == bool(args.from_page_export):
        parser.error('Choose exactly one of --image and --from-page-export')
    out = args.out.resolve()
    if out.exists():
        raise ValueError('Use a new directory to preserve first predictions')
    out.mkdir(parents=True)
    previous = args.from_page_export
    if args.image:
        prior = out / 'all-first-stages'
        subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'round89/recognize_page.py'),
                        '--image', str(args.image.resolve()), '--out', str(prior)], check=True)
        previous = prior / 'export'
    audit = json.loads((previous / 'audit.json').read_text(encoding='utf-8'))
    result = export(audit['case'], audit['candidate'], audit['geometry_dir'], audit['rows'], out / 'export')
    print(json.dumps({'candidate': result['candidate'], 'lyric_nodes': result['lyric_nodes'],
                      'parenthesized_onsets_added': len(result['additions']),
                      'schema_valid': True, 'whole_score_accuracy_verified': False}, indent=2))


if __name__ == '__main__':
    main()
