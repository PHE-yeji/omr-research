import argparse
import copy
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

import verovio
from lxml import etree

from combined_lyrics import attach, ROOT, sha
sys.path[:0] = [str(ROOT / 'round9'), str(ROOT / 'round87/render-deps')]
from run_checks import schema
from resvg_py import svg_to_bytes

NS = {'m': 'http://www.music-encoding.org/ns/mei'}
XMLID = '{http://www.w3.org/XML/1998/namespace}id'


def imported_placement(mei, addition):
    notes = [n for n in mei.findall('.//m:note', NS)
             if n.get(XMLID) == f'postinsert97-{addition["ordinal"]}']
    assert len(notes) == 1
    node = notes[0]
    parents = {child: parent for parent in mei.iter() for child in parent}
    parent = parents.get(node)
    container = node
    placement = 'note'
    if parent is not None and parent.tag == '{' + NS['m'] + '}chord':
        # MusicXML root-note lyrics are imported onto the chord event.
        # Require the source root to be its first actual note member.
        assert parent.findall('m:note', NS)[0] is node
        container = parent
        placement = 'chord_attack'
    syllables = container.findall(f'm:verse[@n="{addition["verse"]}"]/m:syl', NS)
    assert [''.join(s.itertext()).strip() for s in syllables] == [addition['text']]
    staff = layer = None
    ancestor = node
    while ancestor in parents:
        ancestor = parents[ancestor]
        if ancestor.tag == '{' + NS['m'] + '}layer':
            layer = ancestor.get('n')
        if ancestor.tag == '{' + NS['m'] + '}staff':
            staff = ancestor.get('n')
            break
    return {'placement': placement, 'actual_staff': staff, 'actual_layer': layer,
            'lyric_text': addition['text'], 'verse': addition['verse']}


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=False)
    pages = load(ROOT / 'round97/current-exports32-v1/results.json')['pages']
    assert len(pages) == 32
    validator = schema()
    unchanged = lyrics = pitched = additions = 0
    imported = []
    for page in pages:
        path = Path(page['candidate'])
        audit = load(path.with_name('audit.json'))
        assert sha(path) == page['candidate_sha256']
        assert validator.validate(etree.parse(str(path))), list(validator.error_log)
        assert all(sha(i['path']) == i['sha256'] for i in audit['inputs'])
        previous = E.parse(audit['base_candidate']).getroot()
        current = E.parse(path).getroot()
        geometry = Path(audit['geometry_dir'])
        replay, now = attach(audit['case'], audit['base_candidate'], geometry / 'segmentation.json',
                             geometry / 'systems.json', audit['rows'])
        assert E.tostring(replay) == E.tostring(current)
        assert [(a['ordinal'], a['text'], a['source_symbol']) for a in now['additions']] == [
            (a['ordinal'], a['text'], a['source_symbol']) for a in audit['additions']]
        repeated, again = attach(audit['case'], path, geometry / 'segmentation.json',
                                 geometry / 'systems.json', audit['rows'])
        assert E.tostring(repeated) == E.tostring(current) and again['additions'] == []
        remove_ids = {a['id'] for a in audit['additions']}
        restored = copy.deepcopy(current)
        for note in restored.findall('.//note'):
            for lyric in note.findall('lyric'):
                if lyric.get('id') in remove_ids:
                    note.remove(lyric)
        assert E.tostring(restored) == E.tostring(previous)
        tk = verovio.toolkit()
        tk.setOptions({'inputFrom': 'musicxml'})
        assert tk.loadFile(str(path))
        mei = E.fromstring(tk.getMEI())
        assert all(s.find('m:clef', NS) is not None for s in mei.findall('.//m:staffDef', NS))
        if audit['additions']:
            diagnostic = copy.deepcopy(current)
            for a in audit['additions']:
                diagnostic.findall('.//note')[a['ordinal']].set('id', f'postinsert97-{a["ordinal"]}')
                assert a['source_note']['actual_head_proof']['individual_head_distance_gate_unchanged']
                assert len(a['source_note']['actual_head_proof']['source_group']['bodies']) == 2
                assert a['source_note']['new_lyric_cross_view_proof']['original_score_unchanged'] == a['ocr_score']
            assert tk.loadData(E.tostring(diagnostic, encoding='unicode'))
            mei = E.fromstring(tk.getMEI())
            (out / 'actual-note-verse-diagnostic.mei').write_text(tk.getMEI(), encoding='utf-8')
            for a in audit['additions']:
                placement = imported_placement(mei, a)
                assert placement['actual_staff'] == '2' and placement['actual_layer'] == '1'
                imported.append({**{k: a[k] for k in ['ordinal', 'text', 'source_symbol', 'source_row_id', 'part', 'voice', 'verse', 'ocr_score']},
                                 **placement})
            (out / 'jiewo-p5-after.png').write_bytes(svg_to_bytes(
                svg_path=str(path.with_name('layout-01.svg')), width=1400,
                background='white', font_family='Microsoft YaHei'))
        else:
            assert path.read_bytes() == Path(audit['base_candidate']).read_bytes()
            unchanged += 1
        lyrics += len(current.findall('.//lyric'))
        pitched += len(current.findall('.//pitch'))
        additions += len(audit['additions'])
    assert (unchanged, lyrics, pitched, additions) == (31, 1152, 7543, 1)
    fresh = ROOT / 'round97/fresh-jiewo-p5-v1/export'
    audit = load(fresh / 'audit.json')
    geometry = Path(audit['geometry_dir'])
    replay, now = attach(audit['case'], audit['base_candidate'], geometry / 'segmentation.json',
                         geometry / 'systems.json', audit['rows'])
    assert E.tostring(replay) == E.tostring(E.parse(fresh / 'candidate.musicxml').getroot())
    assert len(now['additions']) == 1 and audit['lyric_nodes'] == 72
    assert load(geometry / 'geometry-audit.json')['historical_geometry_or_candidates_used'] is False
    assert load(audit['rows'])['historical_ocr_rows_or_candidates_used'] is False
    seals = []
    for version in list(range(82, 91)) + [93, 94, 95, 96]:
        files = load(ROOT / f'round{version}/checkpoint-files-v1.json')
        assert all(sha(f['path']) == f['sha256'] for f in files)
        seals.append({'round': version, 'files': len(files), 'unchanged': True})
    result = {'date': '2026-11-25', 'pages': 32, 'new_lyrics': additions,
              'lyric_nodes': lyrics, 'pitched_nodes': pitched, 'unchanged_xml_bytes': unchanged,
              'all_music_context_and_old_lyrics_exact': True,
              'all32_code_replay_and_idempotence_pass': True,
              'all32_schema_and_actual_imported_clefs_pass': True,
              'actual_imported_lyric_note_verse': imported,
              'fresh_original_image_reproduces_one_new_lyric': True,
              'original_ocr_scores_and_boxes_unchanged': True,
              'previous_sealed_files': seals,
              'complete_new_source_row_text_equal': False,
              'full_lyric_accuracy_verified': False, 'whole_score_accuracy_verified': False,
              'general_goal_complete': False}
    (out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
