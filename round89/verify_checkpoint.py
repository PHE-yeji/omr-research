"""Current lyric export audit; selected-row accuracy failures stay failures."""
import copy
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round89'), str(ROOT / 'round9')]
from source_lyrics import attach
from run_checks import schema

load = lambda p: json.loads(p.read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def without_added(root, ids):
    result = copy.deepcopy(root)
    for n in result.findall('.//note'):
        for lyric in n.findall('lyric'):
            if lyric.get('id') in ids:
                n.remove(lyric)
    return result


def main():
    cohort = load(ROOT / 'round89/current-exports32-v2/results.json')
    assert len(cohort['pages']) == cohort['pages_count'] == 32
    validator = schema()
    count = 0
    for row in cohort['pages']:
        path = Path(row['candidate'])
        assert sha(path) == row['candidate_sha256']
        assert validator.validate(etree.parse(str(path)))
        audit = load(path.parent / 'audit.json')
        current = E.parse(path).getroot()
        base = E.parse(path.parent / 'music-before-lyrics/candidate.musicxml').getroot()
        ids = {p['id'] for p in audit['additions']}
        assert len(ids) == len(audit['additions']) == len(current.findall('.//lyric')) == row['lyrics']
        assert E.tostring(without_added(current, ids)) == E.tostring(base)
        assert all(sha(Path(r['path'])) == r['sha256'] for r in audit['inputs'])
        notes = current.findall('.//note')
        for addition in audit['additions']:
            n = notes[addition['ordinal']]
            assert n.find('pitch') is not None and n.find('grace') is None
            assert n.findtext('voice', '1') == addition['voice'] and n.findtext('staff', '1') == addition['staff']
            assert n.find(f"lyric[@id='{addition['id']}']").findtext('text') == addition['text']
        mei = E.parse(path.parent / 'imported.mei').getroot()
        ns = {'m': 'http://www.music-encoding.org/ns/mei'}
        assert all(d.find('m:clef', ns) is not None for d in mei.findall('.//m:staffDef', ns))
        if row['work'].startswith('new-'):
            assert row['lyrics'] == 0
        count += row['lyrics']
    assert count == cohort['lyric_nodes'] == 1142
    fresh = [('taohua', 1, 2, 60), ('chishui', 4, 1, 47),
             ('jiewo', 4, 1, 58), ('yingshanhong', 2, 1, 31)]
    rerun = []
    for work, page, version, expected in fresh:
        folder = ROOT / f'round89/fresh-{work}-p{page}-v{version}'
        audit = load(folder / 'export/audit.json')
        geometry = load(folder / 'independent-geometry/geometry-audit.json')
        ocr = load(folder / 'source-lyrics/rows.json')
        assert geometry['historical_geometry_or_candidates_used'] is False
        assert ocr['historical_ocr_rows_or_candidates_used'] is False
        root, actual = attach(folder / 'first-prediction', folder / 'export/music-before-lyrics/candidate.musicxml',
                              folder / 'independent-geometry/segmentation.json', folder / 'independent-geometry/systems.json',
                              folder / 'source-lyrics/rows.json')
        current = E.parse(folder / 'export/candidate.musicxml').getroot()
        assert E.tostring(root) == E.tostring(current)
        assert len(actual['additions']) == len(root.findall('.//lyric')) == expected
        assert sha(folder / 'first-prediction/source.png') == geometry['image_sha256'] == ocr['source']['sha256']
        rerun.append({'work': work, 'page': page, 'lyrics': expected,
                      'current_association_reproduces_fresh_output': True})
    evaluation = load(ROOT / 'round89/source-row-evaluation-v1.json')
    assert evaluation['selected_rows'] == 5 and evaluation['complete_selected_text_rows_equal'] == 3
    assert evaluation['all_selected_rows_pass'] is False
    sealed = []
    for version in [82, 83, 84, 85, 86, 87, 88]:
        files = load(ROOT / f'round{version}/checkpoint-files-v1.json')
        assert all(sha(Path(r['path'])) == r['sha256'] for r in files)
        sealed.append({'round': version, 'files': len(files), 'unchanged': True})
    frozen = load(ROOT / 'round89/frozen-code-and-fresh-candidates-v1.json')
    assert all(sha(Path(r['path'])) == r['sha256'] for r in frozen)
    result = {'date': '2026-11-25', 'saved_source_cases': 32, 'all32_schema_and_imported_clefs_pass': True,
              'fresh_source_ocr_runs': 32, 'current_lyric_nodes': count,
              'all_non_lyric_music_context_and_old_marks_exact': True,
              'fresh_all_stage_image_runs': rerun, 'four_no_lyrics_image_cases_remain_zero_lyrics': True,
              'integer_pixel_source_text_proofs': cohort['new_integer_pixel_proofs'],
              'complete_selected_lyric_rows_equal': 3, 'complete_selected_lyric_rows_tested': 5,
              'selected_rows_all_pass': False, 'prior_sealed_files': sealed,
              'whole_score_accuracy_verified': False, 'full_lyric_accuracy_verified': False,
              'complete_melisma_and_cross_page_lyrics_verified': False, 'general_goal_complete': False}
    (ROOT / 'round89/checkpoint-verification-v1.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
