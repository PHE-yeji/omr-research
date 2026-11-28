"""Keep the previous complete-row requirements; partial recovery is not pass."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    references = json.loads((ROOT / 'round89/source-row-reference-v1.json').read_text(encoding='utf-8'))
    results = []
    for row in references['rows']:
        folder = f"{row['work']}/page-{row['page']:02}"
        current = ROOT / 'round90/current-exports32-v1' / folder / 'audit.json'
        audit = json.loads(current.read_text(encoding='utf-8'))
        original = json.loads(Path(audit['base_candidate']).with_name('audit.json').read_text(encoding='utf-8'))
        selected = [a for a in original['additions'] + audit['additions'] if a['source_row_id'] == row['row_id']]
        selected.sort(key=lambda a: sum(q[0] for q in a['source_box']) / len(a['source_box']))
        observed = ''.join(c for a in selected for c in a['text'] if '\u4e00' <= c <= '\u9fff')
        identity = bool(selected) and all(a['part'] == row['part'] and a['verse'] == row['verse'] for a in selected)
        results.append({**row, 'observed_cjk': observed, 'complete_text_equal': observed == row['expected_cjk'],
                        'selected_part_and_verse_equal': identity, 'candidate': audit['candidate']})
    result = {'rows': results, 'selected_rows': len(results),
              'complete_selected_rows_equal': sum(r['complete_text_equal'] for r in results),
              'all_selected_rows_pass': all(r['complete_text_equal'] and r['selected_part_and_verse_equal'] for r in results),
              'nonblind_previously_seen_source_controls': True,
              'punctuation_and_full_melisma_spans_not_evaluated': True,
              'full_lyric_accuracy_verified': False}
    (ROOT / 'round90/source-row-evaluation-v1.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
