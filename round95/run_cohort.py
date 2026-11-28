import argparse
import importlib.util
import json
from pathlib import Path

from source_tremolo_export import ROOT

spec = importlib.util.spec_from_file_location('tremolo_page95', Path(__file__).with_name('recognize_page.py'))
entry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(entry)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    pages = []
    for old in entry.load(ROOT / 'round94/current-exports32-v2/results.json')['pages']:
        source = entry.load(Path(old['candidate']).with_name('audit.json'))
        result = entry.export(source['case'], source['candidate'], source['geometry_dir'],
            source['rows'], args.out / old['work'] / f'page-{old["page"]:02}')
        record = {'work': old['work'], 'page': old['page'], 'candidate': result['candidate'],
                  'candidate_sha256': result['candidate_sha256'], 'source': source['candidate'],
                  'source_sha256': result['base_candidate_sha256'],
                  'lyrics': result['lyric_nodes'], 'source_tremolo_pairs': len(result['changes'])}
        pages.append(record)
        (args.out / 'progress.json').write_text(json.dumps(pages, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(record, ensure_ascii=False), flush=True)
    result = {'pages': pages, 'pages_count': len(pages),
              'source_tremolo_pairs': sum(p['source_tremolo_pairs'] for p in pages),
              'lyric_nodes': sum(p['lyrics'] for p in pages),
              'whole_score_accuracy_verified': False, 'full_lyric_accuracy_verified': False,
              'playback_tremolo_alternation_verified': False, 'general_goal_complete': False}
    (args.out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'pages'}), flush=True)


if __name__ == '__main__':
    main()
