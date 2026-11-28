"""Evaluation-only source-checked added-note references and old-note deltas."""
import argparse
import json
from pathlib import Path
from evaluate_results import ROOT, identities, source_delta, verify, schema, load

# Read manually from original images, their visible clefs, key signatures,
# beams and bar positions. These values are never loaded by recovery/inference.
REFERENCE = [
    ('taohua', 4, 2, 'D3', '1/2', '3/2'),
    ('chishui', 2, 5, 'C5', '1/4', '7/4'),
    ('chishui', 6, 3, 'C5', '1/4', '3/4'),
    ('chishui', 6, 0, 'A4', '1/4', '3/4'),
    ('chishui', 7, 3, 'C5', '1/4', '3/4'),
    ('yingshanhong', 4, 10, 'E(1)3', '1/4', '3/4'),
    ('yingshanhong', 5, 1, 'A(1)4', '1/4', '3/4'),
    ('jiewo', 6, 4, 'A(-1)4', '1/4', '1'),
    ('jiewo', 8, 10, 'C(-1)5', '1/4', '5/4'),
]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exports', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    a = p.parse_args(); assert not a.out.exists()
    stable = load(ROOT / 'round101/cohort38-v2/results.json')['pages']
    validator = schema(); pages = []; checked = []
    for row in load(a.exports / 'results.json'):
        candidate = Path(row['candidate']); root, audit, mei = verify(candidate, validator)
        old = next(p for p in stable if p['work'] == row['work'] and p['page'] == row['page'])
        before = Path(old['candidate']); delta = source_delta(before, candidate)
        original, new = identities(before), identities(candidate)
        old_changes = delta['changed_original_source_ids']
        assert not delta['missing_original_source_ids'], delta
        for change in old_changes:
            assert len(change['before']) == len(change['after'])
            for prior, after in zip(change['before'], change['after']):
                for key in ['pitch', 'duration', 'onset', 'lyric', 'voice', 'staff', 'part', 'measure', 'ties']:
                    assert prior[key] == after[key], (row['work'], row['page'], change['source'], key)
        added_ids = [tuple(k) for k in delta['new_source_ids']]
        expected = [ref for ref in REFERENCE if ref[:2] == (row['work'], row['page'])]
        assert len(added_ids) == len(expected), (row, added_ids, expected)
        for _, _, source_staff, pitch, duration, onset in expected:
            keys = [k for k in added_ids if k[1] == source_staff]; assert len(keys) == 1
            notes = new[keys[0]]; assert len(notes) == 1
            n = notes[0]; assert (n['pitch'], n['duration'], n['onset']) == (pitch, duration, onset), n
            checked.append(dict(work=row['work'], page=row['page'], source_staff=source_staff,
                                pitch=pitch, duration=duration, onset=onset, lyric=n['lyric']))
        pages.append(dict(work=row['work'], page=row['page'], new_notes=len(added_ids),
            existing_sources=len(original), original_source_retention=True,
            existing_pitch_duration_onset_lyric_voice_staff_ties_preserved=True,
            changed_old_slur_endpoints=len(old_changes), schema_valid=True, actual_imported_clefs_present=True,
            candidate_sha256=audit['candidate_sha256'], final_xml_byte_identical=before.read_bytes() == candidate.read_bytes()))
        print(row['work'], row['page'], 'new source-checked notes', len(added_ids), flush=True)
    assert len(checked) == 9
    a.out.write_text(json.dumps(dict(pages=pages, source_checked_added_notes=checked,
        evaluation_only=True, whole_score_accuracy_verified=False), ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
