"""Local page recognition with source-supported pitch, clef and lyric export.

Lyric candidates retain OCR/source evidence. Exhaustive text, melisma, rhythm,
voice, cross-page and free-cadenza accuracy is not yet established.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as E

import verovio
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round89'), str(ROOT / 'round84'), str(ROOT / 'round9')]
from source_lyrics import attach, sha
from render_staff_visibility import carry_visibility
from run_checks import schema

spec = importlib.util.spec_from_file_location('pitch_page_export88', ROOT / 'round88/recognize_page.py')
pitch_page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pitch_page)


def export(case, geometry_dir, rows, out):
    case, geometry_dir, rows, out = map(lambda p: Path(p).resolve(), [case, geometry_dir, rows, out])
    out.mkdir(parents=True, exist_ok=False)
    pitch = pitch_page.export(case, geometry_dir / 'segmentation.json', out / 'music-before-lyrics')
    before = Path(pitch['candidate'])
    root, audit = attach(case, before, geometry_dir / 'segmentation.json', geometry_dir / 'systems.json', rows)
    candidate = out / 'candidate.musicxml'
    E.ElementTree(root).write(candidate, encoding='utf-8', xml_declaration=True)
    validator = schema()
    assert validator.validate(etree.parse(str(candidate))), list(validator.error_log)
    tk = verovio.toolkit()
    tk.setOptions({'inputFrom': 'musicxml', 'breaks': 'auto', 'pageWidth': 2100,
                   'pageHeight': 2970, 'scale': 35, 'adjustPageHeight': True,
                   'header': 'none', 'footer': 'none', 'font': 'Leipzig'})
    assert tk.loadFile(str(candidate))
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
    audit.update(candidate=str(candidate), candidate_sha256=sha(candidate),
                 rows=str(rows), rows_sha256=sha(rows), case=str(case),
                 geometry_dir=str(geometry_dir), base_pitch_audit=str(before.parent / 'audit.json'),
                 schema_valid=True, import_succeeded=True,
                 missing_imported_clef_definitions=missing, visibility_transfer=visibility,
                 lyric_nodes=len(root.findall('.//lyric')), render_log=tk.getLog(),
                 whole_score_accuracy_verified=False)
    (out / 'audit.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding='utf-8')
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--image', type=Path)
    inputs.add_argument('--case', type=Path)
    parser.add_argument('--geometry-dir', type=Path)
    parser.add_argument('--rows', type=Path, help='Optional source OCR evidence with --case')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise ValueError('Use a fresh output directory to preserve first predictions')
    out.mkdir(parents=True)
    case, geometry, rows = args.case, args.geometry_dir, args.rows

    def run(script, *arguments):
        subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / script), *map(str, arguments)], check=True)
    if args.image:
        if geometry or rows:
            raise ValueError('--image creates new geometry and new OCR evidence')
        case, geometry = out / 'first-prediction', out / 'independent-geometry'
        run('round86/read_image.py', '--image', args.image.resolve(), '--out', case)
        run('round89/extract_geometry.py', '--image', case / 'source.png', '--out', geometry)
    if not geometry:
        raise ValueError('--case requires --geometry-dir')
    if not rows:
        run('round89/extract_lyrics.py', '--image', case / 'source.png',
            '--geometry', geometry / 'segmentation.json', '--out', out / 'source-lyrics')
        rows = out / 'source-lyrics/rows.json'
    audit = export(case, geometry, rows, out / 'export')
    print(json.dumps({'candidate': audit['candidate'], 'lyric_nodes': audit['lyric_nodes'],
                      'review_items': len(audit['review']), 'schema_valid': True,
                      'full_lyric_accuracy_verified': False, 'whole_score_accuracy_verified': False}, indent=2))


if __name__ == '__main__':
    main()
