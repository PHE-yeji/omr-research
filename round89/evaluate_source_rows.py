"""Complete selected source rows; preserve real recognition failures."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cjk(text):
    return ''.join(c for c in text if '\u4e00' <= c <= '\u9fff')


def main():
    references = json.loads((ROOT / 'round89/source-row-reference-v1.json').read_text(encoding='utf-8'))
    results = []
    for row in references['rows']:
        work, page = row['work'], row['page']
        folder = f'fresh-{work}-p{page}-v' + ('2' if work == 'taohua' else '1')
        base = ROOT / 'round89' / folder
        audit = json.loads((base / 'export/audit.json').read_text(encoding='utf-8'))
        selected = [r for r in audit['additions'] if r['source_row_id'] == row['row_id']]
        observed = cjk(''.join(r['text'] for r in selected))
        identity = bool(selected) and all(r['part'] == row['part'] and r['verse'] == row['verse'] for r in selected)
        results.append({**row, 'observed_cjk': observed,
                        'whole_selected_row_text_equal': observed == row['expected_cjk'],
                        'selected_part_and_verse_equal': identity,
                        'candidate': audit['candidate'], 'source_role_completeness_verified': False})
    result = {'rows': results, 'selected_rows': len(results),
              'complete_selected_text_rows_equal': sum(r['whole_selected_row_text_equal'] for r in results),
              'all_selected_part_verse_bindings_equal': all(r['selected_part_and_verse_equal'] for r in results),
              'all_selected_rows_pass': all(r['whole_selected_row_text_equal'] and r['selected_part_and_verse_equal'] for r in results),
              'punctuation_not_evaluated_here': True, 'melisma_spans_not_evaluated_here': True,
              'nonblind_previously_seen_development_controls': True,
              'full_lyric_accuracy_verified': False}
    (ROOT / 'round89/source-row-evaluation-v1.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
