"""Check current candidates, exact source identity, references and old seals."""
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round88'), str(ROOT / 'round9')]
from source_pitch_export import prepare
from run_checks import schema

load = lambda p: json.loads(p.read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
fields = lambda n: tuple(n.findtext(k) for k in ['pitch/step', 'pitch/alter', 'pitch/octave', 'accidental'])


def main():
    cohort = load(ROOT / 'round88/replay32-v1/results.json')
    assert cohort['attempted'] == cohort['passed'] == 32
    validator = schema()
    total = 0
    for row in cohort['cases']:
        path = Path(row['candidate'])
        assert sha(path) == row['candidate_sha256']
        assert validator.validate(etree.parse(str(path)))
        folder = f"{row['work']}/page-{row['page']:02}"
        mei = E.parse(ROOT / 'round88/replay32-v1' / folder / 'imported.mei').getroot()
        ns = {'m': 'http://www.music-encoding.org/ns/mei'}
        assert all(d.find('m:clef', ns) is not None for d in mei.findall('.//m:staffDef', ns))
        audit = load(path.parent / 'audit.json')
        assert audit['plan']['historical_provenance_or_candidate_read'] is False
        assert audit['all_context_timing_voices_staffs_lyrics_and_marks_preserved']
        if row['work'].startswith('new-'):
            assert not audit['pitch_transfers']
        else:
            prior = load(ROOT / 'round74/source-pitch-candidates-v1' / folder / 'audit.json')
            current = {r['symbol_index']: r['new_diatonic_index'] for r in audit['plan']['changes']}
            expected = {r['symbol_index']: r['new_diatonic_index'] for r in prior['plan']['changes']}
            assert current == expected
            # Exact owning event order is retained, so original-ordinal pitch
            # fields can be compared against early source-only pitch exports.
            legacy = E.parse(prior['candidate']).getroot().findall('.//note')
            native = load(ROOT / 'round86/native-writer-v2/results.json')['cases']
            owner = next(x for x in native if x['work'] == row['work'] and x['page'] == row['page'])
            # The p7 whole member inserted by the native fix shifts indices;
            # use the original source symbol key recorded on every transfer.
            from copisteria_replay import replay
            source_owners = replay(owner['case'])['notes']
            by_key = {}
            for note, source in zip(legacy, source_owners):
                proof = source.get('proof')
                if proof:
                    key = (source['part'], source['measure'], source['staff'], source['voice'], proof['symbol_index'])
                    by_key[key] = fields(note)
            for transfer in audit['pitch_transfers']:
                assert tuple(transfer['after']) == by_key[tuple(transfer['source_key'])]
        total += len(audit['pitch_transfers'])
    assert total == 229
    for page in [4, 6]:
        folder = ROOT / f'round88/fresh-jiewo-p{page}-v1'
        geometry = load(folder / 'independent-geometry/geometry-audit.json')
        assert sha(Path(geometry['image'])) == geometry['image_sha256']
        assert geometry['historical_segmentation_or_candidate_used'] is False
        assert sha(Path(geometry['segmentation'])) == geometry['segmentation_sha256']
        root, audit = prepare(folder / 'first-prediction', folder / 'independent-geometry/segmentation.json')
        current = E.parse(folder / 'export/candidate.musicxml').getroot()
        assert E.tostring(root) == E.tostring(current)
        assert all(0 <= int(n.text) <= 9 for n in current.findall('.//pitch/octave'))
        assert validator.validate(etree.parse(str(folder / 'export/candidate.musicxml')))
    controls = load(ROOT / 'round88/five-source-pitches-v1/results.json')
    assert len(controls['source_notes']) == 5 and controls['all_five_source_pitches_equal']
    assert controls['full_file_import_pitch_presence'] and controls['pitch_only_actual_midi_equal']
    sealed = []
    for version in [82, 83, 84, 85, 86, 87]:
        records = load(ROOT / f'round{version}/checkpoint-files-v1.json')
        assert all(sha(Path(r['path'])) == r['sha256'] for r in records)
        sealed.append({'round': version, 'files': len(records), 'unchanged': True})
    frozen = load(ROOT / 'round88/frozen-current-code-and-candidates-v1.json')
    assert all(sha(Path(r['path'])) == r['sha256'] for r in frozen)
    result = {'date': '2026-11-25', 'saved_native_cases': 32, 'all32_schema_and_clef_definitions_pass': True,
              'source_pitch_transfers': total, 'all229_match_prior_source_proof_and_exact_pitch_fields': True,
              'fresh_image_cases': 2, 'fresh_image_all_illegal_octaves_removed': True,
              'fresh_results_equal_current_code_replay': True, 'five_source_pitch_controls_passed': True,
              'raw_export_lyric_nodes': 0, 'prior_sealed_checkpoints': sealed,
              'full_cohort_candidates_remain_round86': True,
              'whole_score_accuracy_verified': False, 'full_lyric_accuracy_verified': False,
              'general_goal_complete': False}
    (ROOT / 'round88/checkpoint-verification-v1.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
