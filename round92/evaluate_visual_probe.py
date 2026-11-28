"""Assessment-only; recognizer never imports or opens this reference data."""
import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sung_cjk(text):
    text = re.sub(r'[（(]\s*(?:男|女|男女|男声|女声)\s*[)）]', '', text)
    return ''.join(c for c in text if '\u4e00' <= c <= '\u9fff')


def edit_distance(a, b):
    row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        nxt = [i]
        for j, cb in enumerate(b, 1):
            nxt.append(min(nxt[-1] + 1, row[j] + 1, row[j - 1] + (ca != cb)))
        row = nxt
    return row[-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results', nargs='+', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert not args.out.exists()
    references = {r['id']: r for r in load(HERE / 'probe-inputs-v1/evaluation-only.json')['cases']}
    source_rows = {f"{r['work']}-p{r['page']}-r{r['row_id']}": r
                   for r in load(ROOT / 'round89/source-row-reference-v1.json')['rows']}
    engines = []
    for path in args.results:
        data = load(path)
        controls, rows = [], []
        for a in data['answers']:
            if a['id'] in references:
                expected = references[a['id']]['expected']
                actual = a['text'].strip()
                controls.append({'id': a['id'], 'expected': expected, 'observed': actual,
                                 'kind': references[a['id']]['kind'],
                                 'exact': actual == expected,
                                 'edit_distance': edit_distance(expected, actual)})
            if a['id'] in source_rows:
                expected = source_rows[a['id']]['expected_cjk']
                actual = sung_cjk(a['text'])
                rows.append({'id': a['id'], 'expected_cjk': expected,
                             'raw_observed': a['text'], 'observed_cjk': actual,
                             'complete_cjk_equal': expected == actual,
                             'edit_distance': edit_distance(expected, actual)})
        engines.append({'engine': data['engine'], 'results': str(path.resolve()),
                        'control_exact': sum(c['exact'] for c in controls),
                        'control_total': len(controls),
                        'source_rows_complete_cjk_equal': sum(r['complete_cjk_equal'] for r in rows),
                        'source_rows_total': len(rows), 'controls': controls, 'source_rows': rows,
                        'lyrics_bound_to_correct_notes_verified': False,
                        'punctuation_and_melisma_not_assessed': True,
                        'whole_score_accuracy_verified': False})
    result = {'engines': engines, 'reference_file_assessment_only': True,
              'five_source_rows_nonblind_development_controls': True,
              'general_goal_complete': False}
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps([{k: v for k, v in e.items() if k not in ['controls', 'source_rows']}
                      for e in engines], ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
