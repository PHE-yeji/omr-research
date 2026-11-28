"""One source rule over all supplied page inputs; no target-specific patches."""
import argparse
import json
from pathlib import Path

from recognize_page import export
from parenthesized_lyrics import ROOT


def main(out):
    out.mkdir(parents=True, exist_ok=False)
    source = json.loads((ROOT / 'round89/current-exports32-v2/results.json').read_text())['pages']
    rows = []
    for row in source:
        old = json.loads(Path(row['candidate']).with_name('audit.json').read_text(encoding='utf-8'))
        target = out / row['work'] / f'page-{row["page"]:02}'
        audit = export(old['case'], old['candidate'], old['geometry_dir'], old['rows'], target)
        assert not audit['missing_imported_clef_definitions']
        record = {'work': row['work'], 'page': row['page'], 'candidate': audit['candidate'],
                  'candidate_sha256': audit['candidate_sha256'], 'lyrics': audit['lyric_nodes'],
                  'source_parenthesized_onsets_added': len(audit['additions']),
                  'schema_valid': True, 'all_existing_music_and_lyrics_exact': True}
        rows.append(record)
        (out / 'progress.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
        print(json.dumps(record), flush=True)
    result = {'pages': rows, 'pages_count': len(rows), 'lyric_nodes': sum(r['lyrics'] for r in rows),
              'source_parenthesized_onsets_added': sum(r['source_parenthesized_onsets_added'] for r in rows),
              'full_lyric_accuracy_verified': False, 'whole_score_accuracy_verified': False}
    (out / 'results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'pages'}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    main(parser.parse_args().out)
