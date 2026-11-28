"""Read-only source/candidate audit; write fresh evidence beside prior rounds."""
import hashlib
import json
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as E

import verovio
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round9'), str(ROOT / 'round84'),
                str(ROOT / 'round73'), str(ROOT / 'round87/render-deps')]
from run_checks import schema
from render_staff_visibility import carry_visibility
from resvg_py import svg_to_bytes
from test_source_staff_context import ContextTests
from test_render_staff_visibility import VisibilityTests

NS = {'m': 'http://www.music-encoding.org/ns/mei'}


def definitions(mei):
    return [{'staff': d.get('n'),
             'clefs': [dict(c.attrib) for c in d.findall('m:clef', NS)]}
            for d in mei.findall('.//m:staffDef', NS)]


def main():
    out = ROOT / 'round91/clef-recheck-v1'
    out.mkdir(exist_ok=False)
    validator = schema()
    rows = json.loads((ROOT / 'round90/current-exports32-v1/results.json').read_text(encoding='utf-8'))['pages']
    checked = []
    for row in rows:
        path = Path(row['candidate'])
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == row['candidate_sha256'], path
        assert validator.validate(etree.parse(str(path))), list(validator.error_log)
        tk = verovio.toolkit()
        tk.setOptions({'inputFrom': 'musicxml'})
        assert tk.loadFile(str(path)), path
        defs = definitions(E.fromstring(tk.getMEI()))
        assert defs and all(d['clefs'] for d in defs), (path, defs)
        checked.append({'candidate': str(path), 'sha256': digest,
                        'schema_valid': True, 'actual_imported_staff_definitions': defs})

    relative = 'chishui/page-04/candidate.musicxml'
    oldpath = ROOT / 'round82/final-candidates-v1' / relative
    current = ROOT / 'round90/current-exports32-v1' / relative
    old = verovio.toolkit()
    old.setOptions({'inputFrom': 'musicxml'})
    assert old.loadFile(str(oldpath))
    olddefs = definitions(E.fromstring(old.getMEI()))
    assert not next(d for d in olddefs if d['staff'] == '2')['clefs']

    xml = E.parse(current).getroot()
    tk = verovio.toolkit()
    tk.setOptions({'inputFrom': 'musicxml', 'breaks': 'encoded',
                   'pageWidth': 2100, 'pageHeight': 2970, 'scale': 35,
                   'adjustPageHeight': True, 'header': 'none', 'footer': 'none',
                   'font': 'Leipzig'})
    assert tk.loadFile(str(current))
    mei, visibility = carry_visibility(xml, E.fromstring(tk.getMEI()))
    bass = next(d for d in definitions(mei) if d['staff'] == '2')
    assert any(c.get('shape') == 'F' and c.get('line') == '4' for c in bass['clefs'])
    E.register_namespace('', NS['m'])
    text = E.tostring(mei, encoding='unicode')
    (out / 'current-chishui-p4.mei').write_text(text, encoding='utf-8')
    tk.setOptions({'inputFrom': 'mei'})
    assert tk.loadData(text)
    svg = out / 'current-chishui-p4.svg'
    svg.write_text(tk.renderToSVG(1), encoding='utf-8')
    (out / 'current-chishui-p4.png').write_bytes(svg_to_bytes(
        svg_path=str(svg), background='white', width=1300,
        font_family='Microsoft YaHei'))

    # A known separate MIDI timing failure is retained in round84. These
    # tests target source-backed clef definitions and staff visibility only.
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ContextTests)
    suite.addTest(VisibilityTests('test_declared_hidden_prefix_survives_actual_import'))
    with (out / 'clef-and-visibility-tests.log').open('w', encoding='utf-8') as log:
        tests = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    result = {'date': '2026-11-25', 'pages_checked': len(checked),
              'all_current_candidates_hashes_match': True,
              'all_actual_imported_staff_definitions_have_clefs': True,
              'source_context_and_visibility_tests_run': tests.testsRun,
              'tests_passed': tests.wasSuccessful(),
              'old_chishui_p4_imported_staff_definitions': olddefs,
              'current_chishui_p4_imported_bass': bass,
              'visibility_transfer': visibility,
              'known_separate_midi_regression_not_rerun':
                  'round84/test_render_staff_visibility.py::test_hidden_forward_keeps_exact_duration_in_actual_midi',
              'all_music_and_lyrics_correct_claimed': False,
              'general_goal_complete': False, 'pages': checked}
    (out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k not in ['pages', 'visibility_transfer', 'old_chishui_p4_imported_staff_definitions']}, ensure_ascii=False))
    assert tests.wasSuccessful()


if __name__ == '__main__':
    main()
