"""Local page inference with source-supported pitch and staff-context export.

This exports raw-native events with three source-gated corrections. It does
not yet implement full lyric, rhythm, tremolo, cross-page or cadenza recovery.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as E

import verovio
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round88'), str(ROOT / 'round84'), str(ROOT / 'round9')]
from source_pitch_export import prepare
from render_staff_visibility import carry_visibility
from run_checks import schema


def export(case, segmentation, out):
    case, segmentation, out = Path(case).resolve(), Path(segmentation).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    root, audit = prepare(case, segmentation)
    candidate = out / 'candidate.musicxml'
    E.ElementTree(root).write(candidate, encoding='utf-8', xml_declaration=True)
    validator = schema()
    valid = validator.validate(etree.parse(str(candidate)))
    errors = [str(e) for e in validator.error_log]
    audit.update(candidate=str(candidate), candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),
                 case=str(case), segmentation=str(segmentation), schema_valid=valid,
                 schema_errors=errors, whole_score_accuracy_verified=False,
                 full_lyric_accuracy_verified=False)
    (out / 'audit.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding='utf-8')
    assert valid, errors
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
    for page in range(1, tk.getPageCount() + 1):
        (out / f'layout-{page:02}.svg').write_text(tk.renderToSVG(page), encoding='utf-8')
    ns = {'m': 'http://www.music-encoding.org/ns/mei'}
    missing = [d.get('n') for d in mei.findall('.//m:staffDef', ns) if d.find('m:clef', ns) is None]
    audit.update(visibility_transfer=visibility, missing_imported_clef_definitions=missing,
                 import_succeeded=True, render_log=tk.getLog())
    (out / 'audit.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding='utf-8')
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--image', type=Path)
    inputs.add_argument('--case', type=Path)
    parser.add_argument('--segmentation', type=Path, help='Required with --case')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise ValueError('Use a new directory to preserve first predictions')
    out.mkdir(parents=True)
    case, segmentation = args.case, args.segmentation
    if args.image:
        if segmentation:
            raise ValueError('--image always extracts independent geometry from this image')
        case = out / 'first-prediction'
        subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'round86/read_image.py'),
                        '--image', str(args.image.resolve()), '--out', str(case)], check=True)
        geometry = out / 'independent-geometry'
        subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'round88/extract_geometry.py'),
                        '--image', str(args.image.resolve()), '--out', str(geometry)], check=True)
        segmentation = geometry / 'segmentation.json'
    if not segmentation:
        raise ValueError('--case requires independent --segmentation')
    audit = export(case, segmentation, out / 'export')
    print(json.dumps({'candidate': audit['candidate'], 'source_pitch_transfers': len(audit['pitch_transfers']),
                      'schema_valid': audit['schema_valid'],
                      'missing_imported_clef_definitions': audit['missing_imported_clef_definitions'],
                      'whole_score_accuracy_verified': False}, indent=2))


if __name__ == '__main__':
    main()
