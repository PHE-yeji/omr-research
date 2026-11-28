"""Verify all candidate transformations independently of exporter assertions."""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROUND = ROOT / 'round74'
sys.path[:0] = [str(ROOT/'round73'), str(ROOT/'round9'), str(ROOT.parent/'optimal-omr/scripts')]
from test_pitch_export_preservation import canonical as without_pitch
from run_checks import schema
from lxml import etree
from xml_events import analyze

load = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def canonical(node):
    node = copy.deepcopy(node)
    for n in node.iter():
        n.tail = None
        if n.text is not None and not n.text.strip():
            n.text = None
    return ET.tostring(node)

def contexts(root):
    """Read actual XML clock, including each contextual node's original position."""
    result = []
    for pi, part in enumerate(root.findall('part'), 1):
        divisions = 1
        for mi, measure in enumerate(part.findall('measure'), 1):
            clock = F(0)
            for child in measure:
                if child.tag == 'note':
                    if child.find('chord') is None and child.find('grace') is None:
                        clock += F(child.findtext('duration', '0')) / divisions
                elif child.tag in ['forward', 'backup']:
                    clock += F(child.findtext('duration')) / divisions * (-1 if child.tag == 'backup' else 1)
                else:
                    result.append((pi, mi, str(clock), canonical(child)))
                    if child.tag == 'attributes' and child.findtext('divisions'):
                        divisions = int(child.findtext('divisions'))
    return result

def main():
    manifests = [ROOT/'round71/stack-final-frozen-v1.json',
        ROOT/'round72/homr-first-v1-seal.json', ROOT/'round72/ocr-v4-first-seal.json',
        ROOT/'round73/copisteria-first-v1-seal.json',
        ROOT/'round73/copisteria-lyric-candidates-v2/frozen-inputs.json',
        ROUND/'combined-candidates-v2/frozen-inputs.json']
    preserved = {}
    for path in manifests:
        data = load(path)
        rows = data if isinstance(data, list) else data['files']
        for row in rows:
            assert sha(row['path']) == row['sha256'], row['path']
        preserved[str(path)] = len(rows)
    sources = load(ROOT/'round72/source-inventory.json')['works']
    assert len(sources) == 4
    for source in sources:
        assert sha(source['local_copy']) == sha(source['resolved_same_filename_source']) == source['sha256']
    indexed = lambda folder: {(r['work'], r['page']): r for r in load(ROOT/folder/'results.json')['pages']}
    first = indexed('round73/copisteria-first-v1')
    pitch = indexed('round74/source-pitch-candidates-v1')
    lyrics = indexed('round74/lyric-candidates-v1')
    final = indexed('round74/combined-candidates-v2')
    assert len(first) == len(pitch) == len(lyrics) == len(final) == 28
    assert first.keys() == pitch.keys() == lyrics.keys() == final.keys()
    verified = []
    for key, last in final.items():
        records = [first[key], pitch[key], lyrics[key], last]
        for row in records:
            assert row['completed'] and sha(row['candidate']) == row['candidate_sha256']
        roots = [ET.parse(r['candidate']).getroot() for r in records]
        assert without_pitch(roots[0]) == without_pitch(roots[1])
        old, changed = [analyze(Path(r['candidate']))[1] for r in records[:2]]
        invariant = lambda e: {k: v for k, v in e.items() if k not in ['step', 'alter', 'octave', 'accidental']}
        assert list(map(invariant, old)) == list(map(invariant, changed))
        actual_pitch_changes = sum(a != b for a, b in zip(old, changed))
        assert actual_pitch_changes == pitch[key]['changed_pitch_events']
        restored = copy.deepcopy(roots[2])
        count = 0
        for note in restored.iter('note'):
            for lyric in note.findall('lyric'):
                assert lyric.get('id', '').startswith('source-copisteria-lyric-')
                note.remove(lyric)
                count += 1
        assert canonical(restored) == canonical(roots[1])
        assert count == lyrics[key]['proposed_syllables']
        assert analyze(Path(records[1]['candidate'])) == analyze(Path(records[2]['candidate']))
        audit = load(Path(last['candidate']).with_name('audit.json'))
        shifts = {r['note_ordinal_with_rests']: r for r in audit['changed_source_onsets']}
        tails = {int(i): r for i, r in audit['synthetic_tail_changes'].items()}
        removed = {i for i, r in tails.items() if r['remove']}
        before_nodes, after_nodes = [list(r.iter('note')) for r in roots[2:]]
        before_events, after_events = [analyze(Path(r['candidate']))[1] for r in records[2:]]
        assert len(after_nodes) == len(before_nodes) - len(removed)
        provenance = load(ROOT/f'round73/source-provenance-v1/{key[0]}/page-{key[1]:02}/provenance.json')['notes']
        retained = [i for i in range(len(before_nodes)) if i not in removed]
        actual_shifts = 0
        actual_tail_changes = 0
        for i, node, event in zip(retained, after_nodes, after_events):
            expected = dict(before_events[i])
            original_node = copy.deepcopy(before_nodes[i])
            if i in shifts:
                assert expected['onset'] == shifts[i]['old_onset']
                assert not expected['rest']
                expected['onset'] = shifts[i]['new_onset']
                actual_shifts += 1
            if i in tails:
                tail = tails[i]
                assert expected['rest'] and original_node.get('print-object') == 'no'
                assert provenance[i]['proof'] is None
                expected.update(onset=tail['onset'], duration=tail['duration'])
                # Compare every node field; only duration may change in retained scheduler padding.
                original_node.find('duration').text = node.findtext('duration')
                actual_tail_changes += before_events[i] != event
            assert event == expected, (key, i, event, expected)
            assert canonical(original_node) == canonical(node), (key, i, 'node changed')
        for i in removed:
            assert before_nodes[i].get('print-object') == 'no'
            assert before_events[i]['rest'] and provenance[i]['proof'] is None
        assert contexts(roots[2]) == contexts(roots[3]), (key, 'context clock changed')
        accepted = {(r['part'], r['measure']) for r in audit['accepted_bars']}
        for pi, (a, b) in enumerate(zip(roots[2].findall('part'), roots[3].findall('part')), 1):
            for mi, (am, bm) in enumerate(zip(a.findall('measure'), b.findall('measure')), 1):
                if (pi, mi) not in accepted:
                    assert canonical(am) == canonical(bm)
        assert [canonical(n) for n in roots[2].iter('lyric')] == [canonical(n) for n in roots[3].iter('lyric')]
        assert len(list(roots[3].iter('pitch'))) == len(list(roots[0].iter('pitch')))
        schema().assertValid(etree.parse(last['candidate']))
        verified.append({'work': key[0], 'page': key[1], 'pitch_proposals': actual_pitch_changes,
            'pitched_notes': len(list(roots[3].iter('pitch'))), 'candidate_lyrics': count,
            'accepted_clock_bars': len(accepted), 'changed_source_onsets': actual_shifts,
            'scheduled_tail_entries': len(tails), 'retained_tail_events_actually_changed': actual_tail_changes,
            'synthetic_tails_removed': len(removed), 'all_other_note_content_exact': True,
            'all_context_content_and_encoded_positions_exact': True, 'schema_valid': True,
            'entire_source_accuracy_verified': False})
    checks = {}
    for name in ['contacts-controls-v1', 'clock-controls-v1', 'clock-proof-guards-v1',
                 'printed-tuplet-controls-v2', 'actual-clef-controls-v1', 'source-pitch-controls-v1']:
        result = load(ROUND/name/'results.json')
        assert result['all_passed'], name
        checks[name] = len(result['checks'])
    assert not load(ROUND/'printed-tuplet-red-v1/results.json')['all_passed']
    controls = load(ROUND/'control-evaluation-v2/results.json')
    assert all(r['full_equal'] for r in controls['vocal_lanes'])
    assert sum(r['matches'] for r in controls['vocal_lanes']) == 70
    assert controls['selected_bass_system']['full_equal']
    assert controls['selected_bass_system']['matches'] == 17
    assert controls['complete_two_bar_piano_comparison'][-1]['full_equal']
    assert controls['music21_import']['all16_pitch_onset_duration_and_staff_fields_equal']
    midi = load(ROUND/'piano-midi-v2/results.json')
    assert sha(midi['candidate']) == midi['candidate_sha256']
    assert midi['all16_sounding_pitch_onset_duration_equal_to_independent_reference_midi']
    assert not midi['literal_written_duration_equal']
    assert midi['default_note_off_gap_ticks'] == 1
    render = load(ROUND/'final-render-v2/results.json')['pages']
    assert len(render) == 28 and all(r['loaded'] for r in render)
    browser = load(ROUND/'report-preview-verification-v2.json')
    assert browser['articles'] == 28 and browser['images'] == 56
    assert not any(browser[k] for k in ['missingFiles', 'brokenImages', 'overflow', 'mobileOverflow'])
    result = {'date': '2026-11-25', 'all28_pages_checked': True, 'original_pdfs_unchanged': 4,
        'preserved_manifest_counts': preserved, 'pages': verified, 'controls': checks,
        'totals': {k: sum(r[k] for r in verified) for k in ['pitch_proposals', 'pitched_notes',
            'candidate_lyrics', 'accepted_clock_bars', 'changed_source_onsets', 'scheduled_tail_entries',
            'retained_tail_events_actually_changed', 'synthetic_tails_removed']},
        'selected_vocal_events_exact': 70, 'selected_bass_system_exact': 17,
        'selected_complete_piano_bars_notes_exact': 16, 'controls_overlap': True,
        'midi_equal_to_independent_reference': True, 'midi_written_duration_gap_ticks': 1,
        'whole_score_perfect_support_verified': False, 'full_lyric_accuracy_verified': False,
        'all_original_requirements_met': False, 'general_goal_complete': False}
    (ROUND/'checkpoint-verification-v2.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({k:v for k,v in result.items() if k not in ['pages','preserved_manifest_counts']}, indent=2))

if __name__ == '__main__':
    main()
