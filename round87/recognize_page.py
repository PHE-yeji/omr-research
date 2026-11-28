"""New local image -> native prediction -> source-supported chords and clefs.

Preserves the first prediction. This does not apply historical candidates or
claim complete Chinese lyric, rhythm, tremolo or cross-page recognition.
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
sys.path[:0] = [str(ROOT / 'round87'), str(ROOT / 'round84'), str(ROOT / 'round9')]
from page_export import prepare
from render_staff_visibility import carry_visibility
from run_checks import schema


def export(case, out):
    case, out = Path(case).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    root, native, changes = prepare(case)
    candidate = out / 'candidate.musicxml'
    if changes:
        E.ElementTree(root).write(candidate, encoding='utf-8', xml_declaration=True)
    else:
        candidate.write_text(native['candidate_xml'], encoding='utf-8')
    validator = schema()
    assert validator.validate(etree.parse(str(candidate))), list(validator.error_log)
    tk = verovio.toolkit()
    tk.setOptions({'inputFrom': 'musicxml', 'breaks': 'auto', 'pageWidth': 2100,
                   'pageHeight': 2970, 'scale': 35, 'adjustPageHeight': True,
                   'header': 'none', 'footer': 'none', 'font': 'Leipzig'})
    assert tk.loadFile(str(candidate))
    imported, visibility = carry_visibility(root, E.fromstring(tk.getMEI()))
    E.register_namespace('', 'http://www.music-encoding.org/ns/mei')
    mei = E.tostring(imported, encoding='unicode')
    (out / 'imported.mei').write_text(mei, encoding='utf-8')
    if visibility:
        tk.setOptions({'inputFrom': 'mei', 'breaks': 'encoded'})
        assert tk.loadData(mei)
    for p in range(1, tk.getPageCount() + 1):
        (out / f'layout-{p:02}.svg').write_text(tk.renderToSVG(p), encoding='utf-8')
    ns = {'m': 'http://www.music-encoding.org/ns/mei'}
    missing = [d.get('n') for d in imported.findall('.//m:staffDef', ns)
               if d.find('m:clef', ns) is None]
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    result = {'case': str(case), 'candidate': str(candidate),
              'candidate_sha256': sha(candidate),
              'source_musicxml_sha256': sha(case / 'source.musicxml'),
              'context_changes': changes,
              'whole_second_attachments': native['extended_attachments'],
              'native_notes': native['native_notes'],
              'native_notes_are_pre_context_and_context_preserves_all_notes': True,
              'visibility_transfer': visibility,
              'missing_imported_clef_definitions': missing,
              'schema_valid': True, 'historical_candidates_used': False,
              'manual_transcription_used': False, 'whole_score_accuracy_verified': False,
              'full_lyric_accuracy_verified': False,
              'scope': 'native inference plus source-supported whole-second and delayed-entry context only'}
    (out / 'audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--image', type=Path)
    inputs.add_argument('--case', type=Path, help='Saved raw model reading, not corrected candidate')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise ValueError('Choose a fresh output directory to preserve first predictions')
    out.mkdir(parents=True)
    case = args.case
    if args.image:
        case = out / 'first-prediction'
        subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'round86/read_image.py'),
                        '--image', str(args.image.resolve()), '--out', str(case)], check=True)
    result = export(case, out / 'export')
    print(json.dumps({k: result[k] for k in ['candidate', 'missing_imported_clef_definitions',
                                            'schema_valid', 'whole_score_accuracy_verified']}, indent=2))


if __name__ == '__main__':
    main()
