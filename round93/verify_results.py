"""Full cohort replay, independent import placement, and unchanged-source audit."""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

import verovio
from lxml import etree

from glyph_scope_lyrics import attach, ROOT
sys.path[:0] = [str(ROOT / 'round9'), str(ROOT / 'round87/render-deps')]
from run_checks import schema
from resvg_py import svg_to_bytes

NS = {'m': 'http://www.music-encoding.org/ns/mei'}
XMLID = '{http://www.w3.org/XML/1998/namespace}id'


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=False)
    cohort = load(ROOT / 'round93/current-exports32-v3/results.json')
    assert len(cohort['pages']) == 32
    validator = schema()
    unchanged = 0
    imports = []
    total = 0
    for item in cohort['pages']:
        path = Path(item['candidate'])
        audit = load(path.with_name('audit.json'))
        assert sha(path) == item['candidate_sha256']
        assert validator.validate(etree.parse(str(path))), list(validator.error_log)
        assert all(sha(i['path']) == i['sha256'] for i in audit['inputs'])
        before = E.parse(audit['base_candidate']).getroot()
        after = E.parse(path).getroot()
        replayed, replay_audit = attach(audit['case'], audit['base_candidate'],
            Path(audit['geometry_dir']) / 'segmentation.json',
            Path(audit['geometry_dir']) / 'systems.json', audit['rows'])
        assert E.tostring(replayed) == E.tostring(after)
        assert [(a['ordinal'], a['text'], a['source_symbol']) for a in replay_audit['additions']] == [
            (a['ordinal'], a['text'], a['source_symbol']) for a in audit['additions']]
        ids = {a['id'] for a in audit['additions']}
        restored = copy.deepcopy(after)
        for node in restored.findall('.//note'):
            for lyric in node.findall('lyric'):
                if lyric.get('id') in ids:
                    node.remove(lyric)
        assert E.tostring(before) == E.tostring(restored)
        tk = verovio.toolkit()
        tk.setOptions({'inputFrom': 'musicxml'})
        assert tk.loadFile(str(path))
        mei = E.fromstring(tk.getMEI())
        assert all(d.find('m:clef', NS) is not None for d in mei.findall('.//m:staffDef', NS))
        if audit['additions']:
            diagnostic = copy.deepcopy(after)
            for a in audit['additions']:
                assert a['source_note']['actual_head_proof']['actual_box_ink_fraction'] >= .2
                diagnostic.findall('.//note')[a['ordinal']].set('id', f'scope-check-n{a["ordinal"]}')
            assert tk.loadData(E.tostring(diagnostic, encoding='unicode'))
            mei = E.fromstring(tk.getMEI())
            (out / 'chishui-p8-diagnostic.mei').write_text(tk.getMEI(), encoding='utf-8')
            for a in audit['additions']:
                notes = [n for n in mei.findall('.//m:note', NS)
                         if n.get(XMLID) == f'scope-check-n{a["ordinal"]}']
                assert len(notes) == 1
                syllables = notes[0].findall(f'm:verse[@n="{a["verse"]}"]/m:syl', NS)
                assert [''.join(s.itertext()).strip() for s in syllables] == [a['text']]
                imports.append({k: a[k] for k in ['ordinal', 'text', 'source_symbol', 'source_row_id', 'part', 'voice', 'verse']})
            svg = path.with_name('layout-01.svg')
            (out / 'chishui-p8-after.png').write_bytes(svg_to_bytes(
                svg_path=str(svg), width=1400, background='white', font_family='Microsoft YaHei'))
        else:
            assert path.read_bytes() == Path(audit['base_candidate']).read_bytes()
            unchanged += 1
        total += len(after.findall('.//lyric'))
    assert (total, unchanged, len(imports)) == (1149, 31, 2)
    fresh = ROOT / 'round93/fresh-chishui-p8-v1/export'
    audit = load(fresh / 'audit.json')
    again, _ = attach(audit['case'], audit['base_candidate'],
        Path(audit['geometry_dir']) / 'segmentation.json',
        Path(audit['geometry_dir']) / 'systems.json', audit['rows'])
    assert E.tostring(again) == E.tostring(E.parse(fresh / 'candidate.musicxml').getroot())
    assert len(audit['additions']) == 2 and audit['lyric_nodes'] == 62
    assert load(Path(audit['geometry_dir']) / 'geometry-audit.json')['historical_geometry_or_candidates_used'] is False
    assert load(audit['rows'])['historical_ocr_rows_or_candidates_used'] is False
    old_manifest = load(ROOT / 'round90/checkpoint-files-v1.json')
    assert all(sha(x['path']) == x['sha256'] for x in old_manifest)
    result = {'date': '2026-11-25', 'pages': 32, 'all_current_code_replay_equal': True,
              'all_xsd_and_actual_imported_clefs_pass': True,
              'new_lyrics': 2, 'total_lyrics': total, 'unchanged_candidate_bytes': unchanged,
              'existing_music_context_and_lyrics_exact': True,
              'actual_import_note_verse_placements': imports,
              'fresh_original_image_all_stage_reproduces_two_recoveries': True,
              'original_round90_sealed_files_unchanged': len(old_manifest),
              'whole_score_accuracy_verified': False, 'full_lyric_accuracy_verified': False,
              'complete_melisma_spans_verified': False, 'general_goal_complete': False}
    (out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
