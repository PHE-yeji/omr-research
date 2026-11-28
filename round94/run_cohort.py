import argparse
import importlib.util
import json
from pathlib import Path
from xml.etree import ElementTree as E

from supported_row_lyrics import ROOT
from uncompressed_rows import load

spec = importlib.util.spec_from_file_location('uncompressed_page94', Path(__file__).with_name('recognize_page.py'))
entry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(entry)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    evidence = {(p['work'], p['page']): p['evidence']
                for p in load(ROOT / 'round94/fresh-row-evidence32-v2/results.json')['pages']}
    pages = []
    for page in load(ROOT / 'round93/current-exports32-v3/results.json')['pages']:
        old = load(Path(page['candidate']).with_name('audit.json'))
        result = entry.export(old['case'], old['candidate'], old['geometry_dir'], old['rows'],
            evidence[page['work'], page['page']], args.out / page['work'] / f'page-{page["page"]:02}')
        after = E.parse(result['candidate']).getroot()
        before = E.parse(old['candidate']).getroot()
        ids = {a['id'] for a in result['additions']}
        for note in after.findall('.//note'):
            for lyric in note.findall('lyric'):
                if lyric.get('id') in ids:
                    note.remove(lyric)
        assert E.tostring(before) == E.tostring(after)
        record = {**page, 'source': old['candidate'], 'candidate': result['candidate'],
                  'candidate_sha256': result['candidate_sha256'],
                  'evidence': evidence[page['work'], page['page']],
                  'lyrics': result['lyric_nodes'], 'new_lyrics': result['additions'],
                  'all_existing_music_context_and_lyrics_exact': True}
        pages.append(record)
        (args.out / 'progress.json').write_text(json.dumps(pages, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'work': page['work'], 'page': page['page'],
                          'added': [(a['source_row_id'], a['text']) for a in result['additions']]}, ensure_ascii=False), flush=True)
    result = {'pages': pages, 'pages_count': len(pages), 'lyric_nodes': sum(r['lyrics'] for r in pages),
              'new_lyrics': sum(len(r['new_lyrics']) for r in pages),
              'full_lyric_accuracy_verified': False, 'whole_score_accuracy_verified': False,
              'general_goal_complete': False}
    (args.out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'pages'}), flush=True)


if __name__ == '__main__':
    main()
