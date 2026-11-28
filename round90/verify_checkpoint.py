"""Verify source footprint bindings and actual imported lyric placement."""
import copy
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

import verovio
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round90'), str(ROOT / 'round9')]
from parenthesized_lyrics import attach
from run_checks import schema

load = lambda p: json.loads(p.read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
NS = {'m': 'http://www.music-encoding.org/ns/mei'}
XMLID = '{http://www.w3.org/XML/1998/namespace}id'


def main(out):
    out.mkdir(parents=True, exist_ok=False)
    cohort = load(ROOT / 'round90/current-exports32-v1/results.json')
    assert len(cohort['pages']) == cohort['pages_count'] == 32
    validator = schema()
    count = changed = added = 0
    imports = []
    for row in cohort['pages']:
        path = Path(row['candidate'])
        assert sha(path) == row['candidate_sha256']
        assert validator.validate(etree.parse(str(path)))
        audit = load(path.with_name('audit.json'))
        assert all(sha(Path(x['path'])) == x['sha256'] for x in audit['inputs'])
        root = E.parse(path).getroot()
        previous = E.parse(audit['base_candidate']).getroot()
        assert sha(Path(audit['base_candidate'])) == audit['base_candidate_sha256']
        ids = {a['id'] for a in audit['additions']}
        restored = copy.deepcopy(root)
        for node in restored.findall('.//note'):
            for lyric in node.findall('lyric'):
                if lyric.get('id') in ids:
                    node.remove(lyric)
        assert E.tostring(restored) == E.tostring(previous)
        # Reproduce the final code, including its existing-source-glyph guard,
        # on every saved input; none of the original seals are overwritten.
        replayed, now = attach(audit['case'], audit['base_candidate'],
            Path(audit['geometry_dir']) / 'segmentation.json', Path(audit['geometry_dir']) / 'systems.json', audit['rows'])
        assert E.tostring(replayed) == E.tostring(root)
        assert [(a['ordinal'], a['text'], a['source_symbol']) for a in now['additions']] == [
            (a['ordinal'], a['text'], a['source_symbol']) for a in audit['additions']]
        mei = E.parse(path.with_name('imported.mei')).getroot()
        assert all(d.find('m:clef', NS) is not None for d in mei.findall('.//m:staffDef', NS))
        if audit['additions']:
            changed += 1
            diagnostic = copy.deepcopy(root)
            notes = diagnostic.findall('.//note')
            for a in audit['additions']:
                notes[a['ordinal']].set('id', f'check-n{a["ordinal"]}')
            tk = verovio.toolkit()
            tk.setOptions({'inputFrom': 'musicxml'})
            assert tk.loadData(E.tostring(diagnostic, encoding='unicode'))
            imported = E.fromstring(tk.getMEI())
            (out / f'{row["work"]}-p{row["page"]}-diagnostic.mei').write_text(tk.getMEI(), encoding='utf-8')
            for a in audit['additions']:
                matches = [n for n in imported.findall('.//m:note', NS) if n.get(XMLID) == f'check-n{a["ordinal"]}']
                assert len(matches) == 1
                syllables = matches[0].findall(f'm:verse[@n="{a["verse"]}"]/m:syl', NS)
                assert [''.join(s.itertext()).strip() for s in syllables] == [a['text']]
                imports.append({'work': row['work'], 'page': row['page'], 'ordinal': a['ordinal'],
                                'text': a['text'], 'part': a['part'], 'voice': a['voice'],
                                'source_symbol': a['source_symbol'], 'actual_import_note_lyric_equal': True})
            added += len(audit['additions'])
        else:
            assert path.read_bytes() == Path(audit['base_candidate']).read_bytes()
        count += len(root.findall('.//lyric'))
    assert (count, changed, added) == (1147, 3, 5)
    fresh = ROOT / 'round90/fresh-yingshanhong-p2-v1'
    audit = load(fresh / 'export/audit.json')
    assert len(audit['additions']) == 3 and audit['lyric_nodes'] == 34
    tree, _ = attach(audit['case'], audit['base_candidate'], Path(audit['geometry_dir']) / 'segmentation.json',
                     Path(audit['geometry_dir']) / 'systems.json', audit['rows'])
    assert E.tostring(tree) == E.tostring(E.parse(fresh / 'export/candidate.musicxml').getroot())
    geometry = load(fresh / 'all-first-stages/independent-geometry/geometry-audit.json')
    ocr = load(fresh / 'all-first-stages/source-lyrics/rows.json')
    assert geometry['historical_geometry_or_candidates_used'] is False
    assert ocr['historical_ocr_rows_or_candidates_used'] is False
    seals = []
    for version in [82, 83, 84, 85, 86, 87, 88, 89]:
        files = load(ROOT / f'round{version}/checkpoint-files-v1.json')
        assert all(sha(Path(x['path'])) == x['sha256'] for x in files)
        seals.append({'round': version, 'files': len(files), 'unchanged': True})
    result = {'date': '2026-11-25', 'source_cases': 32, 'schema_and_imported_clefs_all_pass': True,
              'lyric_nodes': count, 'parenthesized_onsets_added': added, 'changed_pages': changed,
              'unchanged_candidate_bytes': 32 - changed, 'all_existing_music_context_lyrics_exact': True,
              'all32_current_code_reproduces_candidates': True,
              'actual_imported_note_and_verse_placement': imports,
              'fresh_all_stage_image_run_reproduced_three_new_onsets': True,
              'previous_sealed_files': seals, 'whole_score_accuracy_verified': False,
              'full_lyric_accuracy_verified': False, 'complete_melisma_spans_verified': False,
              'general_goal_complete': False}
    (out / 'results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    main(parser.parse_args().out)
