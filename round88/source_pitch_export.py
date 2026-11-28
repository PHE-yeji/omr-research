"""Source-only pitch reconciliation stage, preserving raw predictions."""
import copy
import hashlib
import sys
import types
from pathlib import Path
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round87'), str(ROOT / 'round74'), str(ROOT / 'round73')]
from page_export import prepare as context_export
from copisteria_replay import reading, replay
from copisteria import write
import source_pitch_outliers as owning
from source_actual_line_clef import read as read_clef


def propose(case, segmentation, gray=None):
    """Reuse the frozen physical proof with live owning-writer provenance.

    The old algorithm requested a historical provenance file. A private
    function namespace supplies an exact replay of this input instead; no
    global bindings or sealed owning files are changed.
    """
    case = Path(case).resolve()
    proof = replay(case)
    expected = (ROOT / 'round73/source-provenance-v1' / case.parent.name /
                case.name / 'provenance.json').resolve()

    def local_load(path):
        if Path(path).resolve() == expected:
            return proof
        if Path(path).resolve() == Path(segmentation).resolve():
            return owning.load(path)
        raise ValueError('Unexpected saved-data dependency in source pitch proof: ' + str(path))

    namespace = {**owning.propose.__globals__, 'load': local_load, 'read_clef': read_clef}
    private = types.FunctionType(owning.propose.__code__, namespace,
                                 owning.propose.__name__, owning.propose.__defaults__)
    plan = private(case, segmentation, gray)
    plan['provenance_source'] = 'exact_owning_writer_replay_of_current_input'
    plan['historical_provenance_or_candidate_read'] = False
    return plan


def _revised_notes(case, changes):
    rd = reading(case)
    for change in changes:
        rd.tok[change['symbol_index']]['pos'] = {
            'v': change['new_position'],
            'source_evidence': 'independent_clef_head_and_five_long_lines'}
    captured = []
    original = write._note

    def tagged(measure, event, *args, **kwargs):
        result = original(measure, event, *args, **kwargs)
        node = measure.findall('note')[-1]
        node.set('source-pitch-proof', str(len(captured)))
        captured.append(event.si)
        return result

    try:
        write._note = tagged
        tree = E.fromstring(write.write(rd))
    finally:
        write._note = original
    rows = []
    for pi, part in enumerate(tree.findall('part'), 1):
        for mi, measure in enumerate(part.findall('measure'), 1):
            for node in measure.findall('note'):
                tag = node.attrib.pop('source-pitch-proof', None)
                sid = captured[int(tag)] if tag is not None else None
                rows.append({'key': (pi, mi, node.findtext('staff', '1'),
                                      node.findtext('voice', '1'), sid), 'node': node})
    return rows


def _pitch(node):
    return tuple(node.findtext(p) for p in ['pitch/step', 'pitch/alter', 'pitch/octave', 'accidental'])


def _without_pitch(node):
    node = copy.deepcopy(node)
    for child in list(node):
        if child.tag in ['pitch', 'accidental']:
            node.remove(child)
    return E.tostring(node)


def _transfer(target, source):
    pitch = target.find('pitch')
    at = list(target).index(pitch)
    target.remove(pitch)
    target.insert(at, copy.deepcopy(source.find('pitch')))
    if target.findtext('accidental') == source.findtext('accidental'):
        return
    if target.find('accidental') is not None:
        target.remove(target.find('accidental'))
    if source.find('accidental') is not None:
        followers = ['time-modification', 'stem', 'notehead', 'notehead-text', 'staff',
                     'beam', 'notations', 'lyric', 'play', 'listen']
        at = next((i for i, n in enumerate(target) if n.tag in followers), len(target))
        target.insert(at, copy.deepcopy(source.find('accidental')))


def prepare(case, segmentation, gray=None):
    root, native, contexts = context_export(case)
    before = copy.deepcopy(root)
    plan = propose(case, segmentation, gray)
    changes = plan['changes']
    permitted = {c['symbol_index']: c for c in changes}
    transferred = []
    if changes:
        original_proof = replay(case)['notes']
        original_nodes = E.parse(Path(case) / 'source.musicxml').getroot().findall('.//note')
        revised = _revised_notes(case, changes)
        assert len(original_nodes) == len(revised) == len(original_proof)
        by_key = {}
        for old, owner, revised_row in zip(original_nodes, original_proof, revised):
            proof = owner.get('proof')
            sid = proof['symbol_index'] if proof else None
            key = (owner['part'], owner['measure'], owner['staff'], owner['voice'], sid)
            assert key == revised_row['key'], 'Pitch replay changed source event identity'
            new = revised_row['node']
            if _pitch(old) == _pitch(new):
                continue
            assert sid in permitted, 'Unsourced downstream pitch change'
            assert new.find('pitch') is not None
            index = int(new.findtext('pitch/octave')) * 7 + 'CDEFGAB'.index(new.findtext('pitch/step'))
            assert index == permitted[sid]['new_diatonic_index']
            assert key not in by_key, 'Ambiguous source role'
            by_key[key] = new
        notes = root.findall('.//note')
        assert len(notes) == len(native['native_notes'])
        used = set()
        for ordinal, (node, owner) in enumerate(zip(notes, native['native_notes'])):
            proof = owner.get('source_proof')
            sid = proof['symbol_index'] if proof else None
            key = (owner['part'], owner['measure'], owner['staff'], owner['voice'], sid)
            if key not in by_key:
                continue
            assert key not in used, 'Duplicated target source role'
            previous = _pitch(node)
            _transfer(node, by_key[key])
            used.add(key)
            transferred.append({'ordinal': ordinal, 'source_symbol': sid,
                                'source_key': key, 'before': previous, 'after': _pitch(node)})
        assert used == set(by_key), 'Missing target source identity'
    assert [_without_pitch(n) for n in before.findall('.//note')] == [
        _without_pitch(n) for n in root.findall('.//note')]
    # Entire context, timing, direction and notation tree stays identical
    # after removing just the permitted pitch and accidental fields.
    a, b = copy.deepcopy(before), copy.deepcopy(root)
    for tree in [a, b]:
        for node in tree.findall('.//note'):
            for child in list(node):
                if child.tag in ['pitch', 'accidental']:
                    node.remove(child)
    assert E.tostring(a) == E.tostring(b)
    assert all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest() == r['sha256'] for r in plan['inputs'])
    return root, {'plan': plan, 'pitch_transfers': transferred, 'context_changes': contexts,
                  'whole_second_attachments': native['extended_attachments'],
                  'all_nonpitch_note_content_preserved': True,
                  'all_context_timing_voices_staffs_lyrics_and_marks_preserved': True,
                  'manual_transcription_used': False, 'historical_candidates_used': False}
