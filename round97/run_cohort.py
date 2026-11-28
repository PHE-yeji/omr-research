import argparse
import importlib.util
import json
from pathlib import Path
from xml.etree import ElementTree as E

from combined_lyrics import ROOT

spec = importlib.util.spec_from_file_location('postinsert_page97', Path(__file__).with_name('recognize_page.py'))
entry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(entry)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    pages = []
    for old in entry.load(ROOT / 'round96/current-exports32-v2/results.json')['pages']:
        audit = entry.load(Path(old['candidate']).with_name('audit.json'))
        result = entry.export(audit['case'], audit['candidate'], audit['geometry_dir'], audit['rows'],
                              args.out / old['work'] / f'page-{old["page"]:02}')
        original = E.parse(old['candidate']).getroot()
        current = E.parse(result['candidate']).getroot()
        identifiers = {l['id'] for l in result['additions']}
        for note in current.findall('.//note'):
            for lyric in note.findall('lyric'):
                if lyric.get('id') in identifiers:
                    note.remove(lyric)
        assert E.tostring(current) == E.tostring(original)
        record = {'work': old['work'], 'page': old['page'], 'source': old['candidate'],
                  'candidate': result['candidate'], 'candidate_sha256': result['candidate_sha256'],
                  'lyrics': result['lyric_nodes'], 'new_lyrics': result['additions'],
                  'all_old_music_context_lyrics_exact': True}
        pages.append(record)
        (args.out / 'progress.json').write_text(json.dumps(pages, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'work': old['work'], 'page': old['page'],
                          'new_lyrics': [(a['source_row_id'], a['text'], a['source_symbol']) for a in result['additions']]}, ensure_ascii=False), flush=True)
    result = {'pages': pages, 'pages_count': len(pages), 'lyric_nodes': sum(p['lyrics'] for p in pages),
              'new_lyrics': sum(len(p['new_lyrics']) for p in pages),
              'full_lyric_accuracy_verified': False, 'whole_score_accuracy_verified': False,
              'general_goal_complete': False}
    (args.out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'pages'}), flush=True)


if __name__ == '__main__':
    main()
