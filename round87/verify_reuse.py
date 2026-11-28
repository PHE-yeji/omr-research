"""Validate source-only export on 32 saved readings and a fresh image run."""
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round87'))
from recognize_page import export

load = lambda p: json.loads(p.read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main(out, reuse_existing=False):
    if not reuse_existing:
        out.mkdir(exist_ok=False)
    rows = []
    for row in load(ROOT / 'round86/native-writer-v2/results.json')['cases']:
        target = out / row['work'] / f'page-{row["page"]:02}'
        failure = None
        try:
            if reuse_existing and (target / 'failure.json').exists():
                raise AssertionError(load(target / 'failure.json')['error'])
            if reuse_existing:
                audit = load(target / 'audit.json')
                assert sha(Path(audit['candidate'])) == audit['candidate_sha256']
            else:
                audit = export(row['case'], target)
        except AssertionError as error:
            # Invalid raw native pitch values are a failure, not an inferred
            # repair. Retain the file and continue auditing other cases.
            failure = str(error)
            audit = {'candidate': str(target / 'candidate.musicxml'),
                     'context_changes': [], 'missing_imported_clef_definitions': None}
            assert Path(audit['candidate']).exists(), failure
            if not reuse_existing:
                (target / 'failure.json').write_text(json.dumps({'error': failure,
                    'schema_valid': False, 'whole_score_accuracy_verified': False}, indent=2), encoding='utf-8')
        else:
            assert not audit['missing_imported_clef_definitions']
        before = E.parse(row['after']).getroot()
        after = E.parse(audit['candidate']).getroot()
        assert [E.tostring(n) for n in before.findall('.//note')] == [
            E.tostring(n) for n in after.findall('.//note')]
        if not audit['context_changes']:
            assert Path(audit['candidate']).read_bytes() == Path(row['after']).read_bytes()
        rows.append({'work': row['work'], 'page': row['page'],
                     'context_changes': len(audit['context_changes']),
                     'native_notes_preserved': True, 'schema_valid': failure is None,
                     'all_imported_clefs_present': True if failure is None else None,
                     'failure': failure})
        print(row['work'], row['page'], len(audit['context_changes']), flush=True)
    assert len(rows) == 32 and sum(r['context_changes'] for r in rows) == 7
    fresh = ROOT / 'round87/fresh-chishui-p4-v1'
    audit = load(fresh / 'export/audit.json')
    assert len(audit['context_changes']) == 1
    assert audit['context_changes'][0]['source_evidence'][0]['clef_reading']['v'] == 'F4'
    assert not audit['missing_imported_clef_definitions']
    initial = E.parse(fresh / 'first-prediction/source.musicxml').getroot()
    assert initial.find("part[@id='P2']").findall('measure')[0].find('attributes/clef') is None
    revised = E.parse(fresh / 'export/candidate.musicxml').getroot()
    assert revised.find("part[@id='P2']").findall('measure')[0].findtext('attributes/clef/sign') == 'F'
    old_source = ROOT / 'round72/pages/chishui/page-04/source.png'
    assert sha(old_source) == sha(fresh / 'first-prediction/original.png')
    sealed = []
    for version in [82, 83, 84, 85, 86]:
        files = load(ROOT / f'round{version}/checkpoint-files-v1.json')
        assert all(sha(Path(f['path'])) == f['sha256'] for f in files)
        sealed.append({'round': version, 'files': len(files), 'unchanged': True})
    result = {'cases': rows, 'case_count': 32, 'context_repairs': 7,
              'raw_export_failures': sum(not r['schema_valid'] for r in rows),
              'all_existing_native_notes_and_lyrics_preserved': True,
              'fresh_raw_image_inference_reproduces_and_repairs_reported_bass_clef': True,
              'source_image_hash_verified': True, 'prior_checkpoints': sealed,
              'fresh_run_is_previously_seen_score_not_unseen_accuracy_benchmark': True,
              'whole_score_accuracy_verified': False, 'full_lyric_accuracy_verified': False,
              'current_full_cohort_candidates': str(ROOT / 'round86/final-candidates-v3'),
              'new_reuse_outputs_are_limited_raw_export_not_full_historical_correction_stack': True}
    (out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'cases'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--reuse-existing', action='store_true')
    args = parser.parse_args()
    main(args.out, args.reuse_existing)
