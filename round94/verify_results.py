"""Replay all32, preserve source hashes, verify actual imported lyric nodes."""
import argparse
import copy
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

import verovio
from lxml import etree

from supported_row_lyrics import attach, ROOT
from uncompressed_rows import load, sha
sys.path[:0] = [str(ROOT / 'round9'), str(ROOT / 'round87/render-deps')]
from run_checks import schema
from resvg_py import svg_to_bytes

NS = {'m': 'http://www.music-encoding.org/ns/mei'}
XMLID = '{http://www.w3.org/XML/1998/namespace}id'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    validator = schema()
    pages = load(ROOT / 'round94/current-exports32-v2/results.json')['pages']
    assert len(pages) == 32
    imports = []
    total = unchanged = 0
    for page in pages:
        path = Path(page['candidate'])
        audit = load(path.with_name('audit.json'))
        assert sha(path) == page['candidate_sha256']
        assert validator.validate(etree.parse(str(path))), list(validator.error_log)
        assert all(sha(i['path']) == i['sha256'] for i in audit['inputs'])
        root = E.parse(path).getroot()
        old = E.parse(audit['base_candidate']).getroot()
        replay, now = attach(audit['case'], audit['base_candidate'],
            Path(audit['geometry_dir']) / 'segmentation.json',
            Path(audit['geometry_dir']) / 'systems.json', audit['rows'], load(page['evidence']))
        assert E.tostring(replay) == E.tostring(root)
        assert [(a['text'], a['ordinal'], a['source_symbol']) for a in now['additions']] == [
            (a['text'], a['ordinal'], a['source_symbol']) for a in audit['additions']]
        restore = copy.deepcopy(root)
        ids = {a['id'] for a in audit['additions']}
        for node in restore.findall('.//note'):
            for lyric in node.findall('lyric'):
                if lyric.get('id') in ids:
                    node.remove(lyric)
        assert E.tostring(restore) == E.tostring(old)
        tk = verovio.toolkit()
        tk.setOptions({'inputFrom': 'musicxml'})
        assert tk.loadFile(str(path))
        mei = E.fromstring(tk.getMEI())
        assert all(d.find('m:clef', NS) is not None for d in mei.findall('.//m:staffDef', NS))
        if audit['additions']:
            diagnostic = copy.deepcopy(root)
            for a in audit['additions']:
                assert a['ocr_score'] == a['uncompressed_visual_support']['original_ocr_score'] < .85
                assert a['source_note']['actual_head_proof']['actual_box_ink_fraction'] >= .2
                diagnostic.findall('.//note')[a['ordinal']].set('id', f'extra94-check-n{a["ordinal"]}')
            assert tk.loadData(E.tostring(diagnostic, encoding='unicode'))
            mei = E.fromstring(tk.getMEI())
            (out / f'{page["work"]}-p{page["page"]}-diagnostic.mei').write_text(tk.getMEI(), encoding='utf-8')
            for a in audit['additions']:
                nodes = [n for n in mei.findall('.//m:note', NS)
                         if n.get(XMLID) == f'extra94-check-n{a["ordinal"]}']
                assert len(nodes) == 1
                syllables = nodes[0].findall(f'm:verse[@n="{a["verse"]}"]/m:syl', NS)
                assert [''.join(s.itertext()).strip() for s in syllables] == [a['text']]
                imports.append({'work': page['work'], 'page': page['page'],
                                **{k: a[k] for k in ['text', 'ordinal', 'source_symbol', 'part', 'voice', 'verse', 'ocr_score']},
                                'raw_uncompressed_character_score': a['uncompressed_visual_support']['uncompressed_ocr_score'],
                                'actual_import_note_and_verse_equal': True})
            svg = path.with_name('layout-01.svg')
            (out / f'{page["work"]}-p{page["page"]}-after.png').write_bytes(svg_to_bytes(
                svg_path=str(svg), width=1400, background='white', font_family='Microsoft YaHei'))
        else:
            assert path.read_bytes() == Path(audit['base_candidate']).read_bytes()
            unchanged += 1
        total += len(root.findall('.//lyric'))
    assert (total, unchanged, len(imports)) == (1151, 30, 2)
    fresh = ROOT / 'round94/fresh-yingshanhong-p2-v1'
    audit = load(fresh / 'export/audit.json')
    replay, replay_audit = attach(audit['case'], audit['base_candidate'],
        Path(audit['geometry_dir']) / 'segmentation.json',
        Path(audit['geometry_dir']) / 'systems.json', audit['rows'],
        load(fresh / 'uncompressed-ocr/evidence.json'))
    assert E.tostring(replay) == E.tostring(E.parse(fresh / 'export/candidate.musicxml').getroot())
    assert len(replay_audit['additions']) == 1 and audit['lyric_nodes'] == 35
    assert load(Path(audit['geometry_dir']) / 'geometry-audit.json')['historical_geometry_or_candidates_used'] is False
    assert load(audit['rows'])['historical_ocr_rows_or_candidates_used'] is False
    fresh6 = ROOT / 'round94/fresh-yingshanhong-p6-v1'
    audit6 = load(fresh6 / 'export/audit.json')
    replay6, additions6 = attach(audit6['case'], audit6['base_candidate'],
        Path(audit6['geometry_dir']) / 'segmentation.json',
        Path(audit6['geometry_dir']) / 'systems.json', audit6['rows'],
        load(fresh6 / 'uncompressed-ocr/evidence.json'))
    assert E.tostring(replay6) == E.tostring(E.parse(fresh6 / 'export/candidate.musicxml').getroot())
    assert len(additions6['additions']) == 1 and audit6['lyric_nodes'] == 15
    assert load(Path(audit6['geometry_dir']) / 'geometry-audit.json')['historical_geometry_or_candidates_used'] is False
    assert load(audit6['rows'])['historical_ocr_rows_or_candidates_used'] is False
    sealed = []
    for version in list(range(82, 91)) + [93]:
        files = load(ROOT / f'round{version}/checkpoint-files-v1.json')
        assert all(sha(x['path']) == x['sha256'] for x in files)
        sealed.append({'round': version, 'files': len(files), 'unchanged': True})
    result = {'date': '2026-11-25', 'pages': 32, 'total_lyric_nodes': total,
              'all32_current_code_replay_equal': True,
              'all32_actual_imported_clefs_and_xsd_pass': True,
              'original_music_context_and_lyrics_exact': True,
              'new_lyrics': len(imports), 'unchanged_candidate_bytes': unchanged,
              'actual_imported_placements': imports,
              'fresh_original_image_reproduces_p2_addition': True,
              'fresh_original_image_reproduces_p6_addition': True,
              'original_ocr_scores_not_inflated': True, 'previous_sealed_files': sealed,
              'full_lyric_accuracy_verified': False, 'whole_score_accuracy_verified': False,
              'complete_melisma_spans_verified': False, 'general_goal_complete': False}
    (out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
