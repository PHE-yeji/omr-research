"""Source-only tremolo stage for current/new page candidates."""
import copy
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round86'), str(ROOT / 'round85'), str(ROOT / 'round73')]
from native_whole_seconds import write_case
from source_double_tremolo import plan, repair


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def without_pitch_and_lyrics(note):
    node = copy.deepcopy(note)
    for child in list(node):
        if child.tag in ['pitch', 'accidental', 'lyric']:
            node.remove(child)
    return E.tostring(node)


def prepare(case, candidate, gray=None):
    case, candidate = Path(case).resolve(), Path(candidate).resolve()
    paths = [case / 'source.png', case / 'source.musicxml', case / 'layout.json',
             case / 'source.reading.json', candidate]
    inputs = [{'path': str(p), 'sha256': sha(p)} for p in paths]
    root = E.parse(candidate).getroot()
    before = copy.deepcopy(root)
    native = write_case(case)
    baseline = E.fromstring(native['candidate_xml'])
    notes = root.findall('.//note')
    source_notes = baseline.findall('.//note')
    assert len(notes) == len(source_notes) == len(native['native_notes'])
    current_roles = [(pi, mi, n.findtext('staff', '1'), n.findtext('voice', '1'))
                     for pi, part in enumerate(root.findall('part'), 1)
                     for mi, measure in enumerate(part.findall('measure'), 1)
                     for n in measure.findall('note')]
    assert current_roles == [(o['part'], o['measure'], o['staff'], o['voice'])
                              for o in native['native_notes']], 'Current part/measure/staff/voice source roles differ'
    owners = []
    for owner in native['native_notes']:
        proof = owner['source_proof']
        owners.append({**{k: owner[k] for k in ['ordinal', 'part', 'measure', 'staff', 'voice']},
                       'proof': None if proof is None else {
                           'symbol_index': proof['symbol_index'],
                           'source_staff_index': proof['source_staff'],
                           'source_box': proof['source_box']}})
    proposals = plan(case, gray)
    canonical_after, _ = repair(baseline, owners, proposals)
    repaired_notes = canonical_after.findall('.//note')
    # Existing fTrem must exactly match this input's source-proved native
    # repair, including part/voice/staff-related note fields. No broad skip.
    for current, source, repaired in zip(notes, source_notes, repaired_notes):
        expected = repaired if current.find('notations/ornaments/tremolo') is not None else source
        assert without_pitch_and_lyrics(current) == without_pitch_and_lyrics(expected), 'Current page source-note identity or rhythm differs from native/source-proved baseline'
    result, changes = repair(root, owners, proposals)
    assert [E.tostring(p) for p in before.findall('.//pitch')] == [E.tostring(p) for p in result.findall('.//pitch')]
    assert [E.tostring(p) for p in before.findall('.//lyric')] == [E.tostring(p) for p in result.findall('.//lyric')]
    assert len(before.findall('.//note')) == len(result.findall('.//note'))
    assert all(sha(i['path']) == i['sha256'] for i in inputs)
    return result, {'changes': changes, 'source_proposals': proposals,
                    'current_native_source_owners': owners,
                    'inputs': inputs, 'old_native_source_replay_exact': native['original_tree_exact'],
                    'all_original_pitches_and_lyrics_exact': True,
                    'original_note_count_preserved': True,
                    'historical_candidate_or_provenance_used': False,
                    'manual_transcription_used': False,
                    'counterfactual_source_pixels_supplied': gray is not None,
                    'playback_tremolo_alternation_verified': False,
                    'whole_score_accuracy_verified': False}
