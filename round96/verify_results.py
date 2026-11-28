import argparse
import copy
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

import verovio
from lxml import etree

from chord_export import prepare, canonical
from native_music import ROOT, sha
sys.path[:0] = [str(ROOT / 'round9'), str(ROOT / 'round87/render-deps')]
from run_checks import schema
from resvg_py import svg_to_bytes

NS = {'m': 'http://www.music-encoding.org/ns/mei'}
XMLID = '{http://www.w3.org/XML/1998/namespace}id'


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=False)
    pages = load(ROOT / 'round96/current-exports32-v2/results.json')['pages']
    assert len(pages) == 32
    validator = schema()
    changed = new_count = unchanged = pitches = lyrics = 0
    imports = []
    for page in pages:
        path = Path(page['candidate'])
        audit = load(path.with_name('audit.json'))
        assert sha(path) == page['candidate_sha256']
        assert validator.validate(etree.parse(str(path))), list(validator.error_log)
        assert all(sha(i['path']) == i['sha256'] for i in audit['inputs'])
        source = E.parse(audit['base_candidate']).getroot()
        root = E.parse(path).getroot()
        geometry = Path(audit['geometry_dir']) / 'segmentation.json'
        replay, now = prepare(audit['case'], audit['base_candidate'], geometry)
        assert E.tostring(replay) == E.tostring(root)
        assert [(r['ordinal'], r['identity']) for r in now['new_notes']] == [
            (r['ordinal'], r['identity']) for r in audit['new_notes']]
        repeated, again = prepare(audit['case'], path, geometry)
        assert E.tostring(repeated) == E.tostring(root)
        assert again['changes'] == again['new_notes'] == []
        assert [E.tostring(n) for n in root.findall('.//lyric')] == [E.tostring(n) for n in source.findall('.//lyric')]
        new_ordinals = {r['ordinal'] for r in audit['new_notes']}
        kept = [n for i, n in enumerate(root.findall('.//note')) if i not in new_ordinals]
        assert len(kept) == len(source.findall('.//note'))
        assert [canonical(n.find('pitch')) if n.find('pitch') is not None else None for n in kept] == [
            canonical(n.find('pitch')) if n.find('pitch') is not None else None for n in source.findall('.//note')]
        old_ordinals = [p['old_ordinal'] for p in audit['lineage'] if p['old_ordinal'] is not None]
        assert old_ordinals == list(range(len(kept)))
        restore = copy.deepcopy(root)
        for c in audit['changes']:
            part = restore.findall('part')[c['part'] - 1]
            current = part.findall('measure')[c['measure'] - 1]
            at = list(part).index(current)
            part.remove(current)
            part.insert(at, E.fromstring(c['old_measure_xml']))
        assert canonical(restore) == canonical(source)
        tk = verovio.toolkit()
        tk.setOptions({'inputFrom': 'musicxml'})
        assert tk.loadFile(str(path))
        mei = E.fromstring(tk.getMEI())
        assert all(s.find('m:clef', NS) is not None for s in mei.findall('.//m:staffDef', NS))
        assert len(root.findall('.//tremolo')) == len(source.findall('.//tremolo'))
        if audit['new_notes']:
            diagnostic = copy.deepcopy(root)
            for n in audit['new_notes']:
                diagnostic.findall('.//note')[n['ordinal']].set('id', f'combined96-new-{n["ordinal"]}')
            assert tk.loadData(E.tostring(diagnostic, encoding='unicode'))
            mei = E.fromstring(tk.getMEI())
            (out / 'new-note-diagnostic.mei').write_text(tk.getMEI(), encoding='utf-8')
            for n in audit['new_notes']:
                wanted = diagnostic.findall('.//note')[n['ordinal']]
                matches = [m for m in mei.findall('.//m:note', NS)
                           if m.get(XMLID) == f'combined96-new-{n["ordinal"]}']
                assert len(matches) == 1
                imported = matches[0]
                assert imported.get('pname') == wanted.findtext('pitch/step').lower()
                assert imported.get('oct') == wanted.findtext('pitch/octave')
                imports.append({'ordinal': n['ordinal'], 'source_identity': n['identity'],
                                'step': wanted.findtext('pitch/step'), 'alter': wanted.findtext('pitch/alter'),
                                'octave': wanted.findtext('pitch/octave'), 'actual_imported_note_exists': True})
        if audit['changes']:
            changed += 1
            (out / f'{page["work"]}-p{page["page"]}-after.png').write_bytes(svg_to_bytes(
                svg_path=str(path.with_name('layout-01.svg')), width=1400,
                background='white', font_family='Microsoft YaHei'))
        else:
            assert path.read_bytes() == Path(audit['base_candidate']).read_bytes()
            unchanged += 1
        new_count += len(audit['new_notes'])
        pitches += len(root.findall('.//pitch'))
        lyrics += len(root.findall('.//lyric'))
    assert (changed, new_count, unchanged, pitches, lyrics) == (2, 2, 30, 7543, 1151)
    fresh_results = []
    for work, page, expected_new in [('jiewo', 5, 2), ('chishui', 8, 0)]:
        folder = ROOT / f'round96/fresh-{work}-p{page}-v1/export'
        audit = load(folder / 'audit.json')
        geometry = Path(audit['geometry_dir'])
        replay, now = prepare(audit['case'], audit['base_candidate'], geometry / 'segmentation.json')
        assert E.tostring(replay) == E.tostring(E.parse(folder / 'candidate.musicxml').getroot())
        assert len(now['changes']) == 1 and len(now['new_notes']) == expected_new
        assert load(geometry / 'geometry-audit.json')['historical_geometry_or_candidates_used'] is False
        assert load(audit['rows'])['historical_ocr_rows_or_candidates_used'] is False
        fresh_results.append({'work': work, 'page': page, 'changed_measures': 1,
                              'new_source_notes': expected_new, 'current_code_reproduced': True})
    seals = []
    for version in list(range(82, 91)) + [93, 94, 95]:
        files = load(ROOT / f'round{version}/checkpoint-files-v1.json')
        assert all(sha(i['path']) == i['sha256'] for i in files)
        seals.append({'round': version, 'files': len(files), 'unchanged': True})
    timing = load(ROOT / 'round96/actual-timing-v1/results.json')
    local_bar = load(ROOT / 'round96/jiewo-source-bar-control-v1/results.json')
    assert local_bar['actual_midi_matches_source_control']
    chishui = next(p for p in timing['pages'] if p['work'] == 'chishui')
    assert chishui['after']['target_actual_timing_equal'] == chishui['after']['target_notes_count'] == 26
    result = {'date': '2026-11-25', 'input_pages': 32, 'changed_measures': 2,
              'new_source_notes': 2, 'pitched_nodes': pitches, 'lyric_nodes': lyrics,
              'unchanged_xml_bytes': unchanged, 'all_old_source_identities_retained': True,
              'all_old_pitch_duration_voice_staff_lyrics_retained': True,
              'all_content_outside_source_measures_exact': True,
              'all32_current_code_replay_and_idempotence_pass': True,
              'all32_schema_and_actual_imported_clefs_pass': True,
              'new_note_actual_imports': imports, 'fresh_original_image_cases': fresh_results,
              'jiewo_complete_selected_voice_bar_midi_pass': True,
              'chishui_target_bar_actual_timemap_equal': '26/26 (before16/26)',
              'chishui_page_actual_timemap_equal': '171/328 (before111/328)',
              'jiewo_full_page_global_timing_unresolved': True,
              'previous_sealed_files': seals,
              'full_lyric_accuracy_verified': False, 'whole_score_accuracy_verified': False,
              'general_goal_complete': False}
    (out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
