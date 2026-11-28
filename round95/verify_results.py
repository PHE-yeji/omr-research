import argparse
import copy
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

import verovio
from lxml import etree

from source_tremolo_export import prepare, ROOT, sha
sys.path[:0] = [str(ROOT / 'round9'), str(ROOT / 'round87/render-deps')]
from run_checks import schema
from resvg_py import svg_to_bytes

NS = {'m': 'http://www.music-encoding.org/ns/mei'}


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=False)
    pages = load(ROOT / 'round95/current-exports32-v1/results.json')['pages']
    assert len(pages) == 32
    validator = schema()
    pairs = changed_pages = changed_notes = total_pitches = total_lyrics = unchanged = 0
    for page in pages:
        path = Path(page['candidate'])
        audit = load(path.with_name('audit.json'))
        assert sha(path) == page['candidate_sha256']
        assert validator.validate(etree.parse(str(path))), list(validator.error_log)
        assert all(sha(i['path']) == i['sha256'] for i in audit['inputs'])
        old = E.parse(audit['base_candidate']).getroot()
        new = E.parse(path).getroot()
        replay, now = prepare(audit['case'], audit['base_candidate'])
        assert E.tostring(replay) == E.tostring(new)
        assert [(c['part'], c['measure'], c['note_ordinals']) for c in now['changes']] == [
            (c['part'], c['measure'], c['note_ordinals']) for c in audit['changes']]
        for tag in ['pitch', 'lyric']:
            assert [E.tostring(n) for n in old.findall('.//' + tag)] == [E.tostring(n) for n in new.findall('.//' + tag)]
        a, b = old.findall('.//note'), new.findall('.//note')
        assert len(a) == len(b)
        allowed = {i for c in audit['changes'] for i in c['note_ordinals']}
        for i, (before, after) in enumerate(zip(a, b)):
            if E.tostring(before) != E.tostring(after):
                assert i in allowed
                changed_notes += 1
        # Replace only the proved affected measures in a diagnostic copy;
        # everything outside those exact source bars must remain byte-exact.
        restored = copy.deepcopy(new)
        for c in audit['changes']:
            part = restored.findall('part')[c['part'] - 1]
            measure = part.findall('measure')[c['measure'] - 1]
            previous = old.findall('part')[c['part'] - 1].findall('measure')[c['measure'] - 1]
            at = list(part).index(measure)
            part.remove(measure)
            part.insert(at, copy.deepcopy(previous))
        assert E.tostring(restored) == E.tostring(old)
        tk = verovio.toolkit()
        tk.setOptions({'inputFrom': 'musicxml'})
        assert tk.loadFile(str(path))
        mei = E.fromstring(tk.getMEI())
        assert all(s.find('m:clef', NS) is not None for s in mei.findall('.//m:staffDef', NS))
        tremolos = mei.findall('.//m:fTrem', NS)
        assert len(tremolos) == len(audit['changes'])
        if audit['changes']:
            assert all(t.get('beams') == '3' for t in tremolos)
            changed_pages += 1
            (out / f'{page["work"]}-p{page["page"]}-after.png').write_bytes(svg_to_bytes(
                svg_path=str(path.with_name('layout-01.svg')), width=1400,
                background='white', font_family='Microsoft YaHei'))
        else:
            assert path.read_bytes() == Path(audit['base_candidate']).read_bytes()
            unchanged += 1
        pairs += len(audit['changes'])
        total_pitches += len(new.findall('.//pitch'))
        total_lyrics += len(new.findall('.//lyric'))
    assert (pairs, changed_pages, changed_notes, total_lyrics, unchanged) == (3, 2, 6, 1151, 30)
    fresh_results = []
    for work in ['chishui', 'yingshanhong']:
        directory = ROOT / f'round95/fresh-{work}-p1-v1/export'
        audit = load(directory / 'audit.json')
        replay, now = prepare(audit['case'], audit['base_candidate'])
        assert E.tostring(replay) == E.tostring(E.parse(directory / 'candidate.musicxml').getroot())
        assert len(now['changes']) == (1 if work == 'chishui' else 2)
        assert load(Path(audit['geometry_dir']) / 'geometry-audit.json')['historical_geometry_or_candidates_used'] is False
        assert load(audit['rows'])['historical_ocr_rows_or_candidates_used'] is False
        fresh_results.append({'work': work, 'fresh_source_tremolo_pairs': len(now['changes']),
                              'first_prediction_and_source_geometry_retained': True})
    timing = load(ROOT / 'round95/actual-timing-v1/results.json')
    chishui = next(p for p in timing['pages'] if p['work'] == 'chishui')
    assert chishui['after']['actual_timing_equal'] == chishui['after']['pitched_non_grace_events'] == 211
    assert chishui['before']['actual_timing_equal'] == 44
    assert chishui['before']['first_part_midi_entry_quarters'] == '24'
    assert chishui['after']['first_part_midi_entry_quarters'] == '22'
    seals = []
    for version in list(range(82, 91)) + [93, 94]:
        files = load(ROOT / f'round{version}/checkpoint-files-v1.json')
        assert all(sha(x['path']) == x['sha256'] for x in files)
        seals.append({'round': version, 'files': len(files), 'unchanged': True})
    result = {'date': '2026-11-25', 'input_pages': 32, 'source_proved_tremolo_pairs': pairs,
              'changed_pages': changed_pages, 'changed_note_nodes': changed_notes,
              'unchanged_candidate_bytes': unchanged, 'pitched_nodes': total_pitches,
              'lyric_nodes': total_lyrics, 'all_original_pitches_lyrics_note_count_preserved': True,
              'all_current_code_replay_equal': True, 'all_schema_and_imported_clefs_pass': True,
              'all_actual_imported_ftrem_notation_preserved': True,
              'fresh_original_image_cases': fresh_results,
              'chishui_first_page_actual_timemap_equal': '211/211 (previous44/211)',
              'chishui_first_page_first_voice_midi_quarters': '24 -> 22',
              'yingshanhong_first_page_other_timing_disagreements_remain': True,
              'actual_timing_consistency_not_source_accuracy': True,
              'playback_tremolo_alternation_verified': False, 'previous_sealed_files': seals,
              'full_lyric_accuracy_verified': False, 'whole_score_accuracy_verified': False,
              'general_goal_complete': False}
    (out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
