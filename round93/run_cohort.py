import argparse
import importlib.util
import json
from pathlib import Path
from xml.etree import ElementTree as E

from glyph_scope_lyrics import ROOT

spec = importlib.util.spec_from_file_location('glyph_scope_recognize93', Path(__file__).with_name('recognize_page.py'))
entry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(entry)
export = entry.export


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    pages = []
    source = json.loads((ROOT / 'round90/current-exports32-v1/results.json').read_text(encoding='utf-8'))['pages']
    for page in source:
        candidate = Path(page['candidate'])
        old = json.loads(candidate.with_name('audit.json').read_text(encoding='utf-8'))
        audit = export(old['case'], candidate, old['geometry_dir'], old['rows'],
                       args.out / page['work'] / f'page-{page["page"]:02}')
        before = E.parse(candidate).getroot()
        after = E.parse(audit['candidate']).getroot()
        added = {a['id'] for a in audit['additions']}
        for node in after.findall('.//note'):
            for lyric in node.findall('lyric'):
                if lyric.get('id') in added:
                    node.remove(lyric)
        assert E.tostring(before) == E.tostring(after)
        record = {**page, 'source': str(candidate), 'candidate': audit['candidate'],
                  'candidate_sha256': audit['candidate_sha256'],
                  'lyrics': audit['lyric_nodes'], 'new_lyrics': audit['additions'],
                  'all_existing_music_context_and_lyrics_exact': True,
                  'actual_imported_staff_definitions_complete': True}
        pages.append(record)
        (args.out / 'progress.json').write_text(json.dumps(pages, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'work': page['work'], 'page': page['page'],
                          'added': [(a['source_row_id'], a['text']) for a in audit['additions']]}, ensure_ascii=False), flush=True)
    result = {'pages': pages, 'pages_count': len(pages),
              'lyrics': sum(p['lyrics'] for p in pages),
              'new_lyrics': sum(len(p['new_lyrics']) for p in pages),
              'full_lyric_accuracy_verified': False, 'whole_score_accuracy_verified': False,
              'general_goal_complete': False}
    (args.out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'pages'}), flush=True)


if __name__ == '__main__':
    main()
