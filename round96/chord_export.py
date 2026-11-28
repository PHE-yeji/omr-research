"""Transfer source-owned native timing changes into current lyric candidates."""
import copy
import collections
import json
import sys
from fractions import Fraction as F
from pathlib import Path
from xml.etree import ElementTree as E

import numpy as np

from native_music import ROOT, whole_only, write_case, new_body_plan, sha
sys.path.insert(0, str(ROOT / 'round95'))
from source_tremolo_export import prepare as checked_previous, plan as tremolo_plan, repair as tremolo_repair, without_pitch_and_lyrics


def canonical(node):
    return (node.tag, tuple(sorted(node.attrib.items())), (node.text or '').strip(),
            tuple(canonical(c) for c in node))


def note_identity_fields(note):
    node = copy.deepcopy(note)
    for child in list(node):
        if child.tag in ['pitch', 'accidental', 'lyric']:
            node.remove(child)
    return canonical(node)


def rows(native):
    counts = collections.Counter()
    result = []
    for owner in native['native_notes']:
        proof = owner['source_proof']
        key = (owner['part'], owner['measure'], owner['staff'], owner['voice'],
               proof['symbol_index'] if proof else None,
               proof['source_staff'] if proof else None)
        counts[key] += 1
        result.append({**owner, 'identity': key + (counts[key],)})
    return result


def _clock(node):
    return node.tag in ['note', 'backup', 'forward']


def _nonclock(measure):
    return [canonical(c) for c in measure if not _clock(c)]


def _aux(note, native):
    result = copy.deepcopy(note)
    for tag in ['chord', 'stem', 'beam']:
        if [canonical(n) for n in result.findall(tag)] == [canonical(n) for n in native.findall(tag)]:
            continue
        for n in result.findall(tag):
            result.remove(n)
        if tag == 'chord':
            at = 0
        else:
            following = {'notehead', 'notehead-text', 'staff', 'beam', 'notations', 'lyric', 'play', 'listen'} if tag == 'stem' else {'notations', 'lyric', 'play', 'listen'}
            at = next((i for i, child in enumerate(result) if child.tag in following), len(result))
        for child in native.findall(tag):
            result.insert(at, copy.deepcopy(child))
            at += 1
    # Native chord changes must not silently change durations or written type.
    for tag in ['duration', 'type', 'voice', 'staff', 'dot', 'time-modification']:
        assert [canonical(n) for n in note.findall(tag)] == [canonical(n) for n in native.findall(tag)], ('Unexpected native field change', tag)
    return result


class MissingNewNoteEvidence(Exception):
    pass


def validate_new(case, segmentation, native_rows, old_notes, old_owners, gray):
    if not native_rows:
        return []
    required = {r['source_proof']['symbol_index'] for r in native_rows}
    plan = new_body_plan(case, segmentation, required, gray)
    geometry = json.loads(Path(segmentation).read_text(encoding='utf-8'))
    layout = json.loads((Path(case) / 'layout.json').read_text(encoding='utf-8'))
    accepted = []
    for row in native_rows:
        proof = row['source_proof']
        symbol = proof['symbol_index']
        choices = [(p, b) for p in plan['proposals'] for b in p['bodies'] if b['symbol'] == symbol]
        if len(choices) != 1:
            raise MissingNewNoteEvidence('Restored native note lacks unique physical body/pitch/value proof')
        group, body = choices[0]
        node = E.fromstring(row['xml'])
        assert (node.findtext('pitch/step'), int(node.findtext('pitch/octave')), node.findtext('type')) == (body['step'], body['octave'], group['type'])
        assert node.find('time-modification') is None and node.find('grace') is None
        # Key alteration is corroborated by already emitted same staff/voice/
        # measure source pitches and absence of explicit accidental glyphs.
        matches = [n for n, owner in zip(old_notes, old_owners)
                   if (owner['part'], owner['measure'], owner['staff'], owner['voice']) ==
                      (row['part'], row['measure'], row['staff'], row['voice'])
                   and n.findtext('pitch/step') == node.findtext('pitch/step')
                   and n.findtext('pitch/octave') == node.findtext('pitch/octave')]
        assert matches and {n.findtext('pitch/alter', '0') for n in matches} == {node.findtext('pitch/alter', '0')}, 'New alteration not corroborated by current same-bar source pitch'
        assert not any(s.get('staff') == group['source_staff'] and s.get('bar') == group['bar']
                       and s['cls'].startswith('accid_') for s in layout['syms'])
        heads = [h for h in geometry['heads'] if np.linalg.norm(np.asarray(h['center']) - body['head']['center']) < .75 * group['unit']]
        if len(heads) != 1:
            raise MissingNewNoteEvidence('Restored source note needs independent physical head')
        accepted.append({'identity': list(row['identity']), 'source_group': group,
                         'source_body': body, 'independent_head': heads[0],
                         'alteration_basis': 'same_source_bar_pitch_and_no_explicit_accidental',
                         'reference_used': False})
    return accepted


def prepare(case, candidate, segmentation, gray=None):
    case, candidate, segmentation = map(lambda p: Path(p).resolve(), [case, candidate, segmentation])
    before = E.parse(candidate).getroot()
    old_native = whole_only(case)
    new_native = write_case(case, segmentation, gray)
    old_tree = E.fromstring(old_native['candidate_xml'])
    new_tree = E.fromstring(new_native['candidate_xml'])
    old_rows, new_rows = rows(old_native), rows(new_native)
    old_nodes = before.findall('.//note')
    # Repeated application is checked against the exact combined native
    # rhythm plus physical tremolo baseline, not just a note-count heuristic.
    source_owners = [{**{k: o[k] for k in ['part', 'measure', 'staff', 'voice']},
                      'proof': None if o['source_proof'] is None else {
                          'symbol_index': o['source_proof']['symbol_index'],
                          'source_staff_index': o['source_proof']['source_staff']}}
                     for o in new_rows]
    canonical_tree, _ = tremolo_repair(new_tree, source_owners, tremolo_plan(case))
    canonical_notes = canonical_tree.findall('.//note')
    affected = {(pi, mi) for pi, (oldpart, newpart) in enumerate(zip(old_tree.findall('part'), new_tree.findall('part')), 1)
                for mi, (oldm, newm) in enumerate(zip(oldpart.findall('measure'), newpart.findall('measure')), 1)
                if canonical(oldm) != canonical(newm)}
    def canonical_clock(measure):
        return [note_identity_fields(child) if child.tag == 'note' else canonical(child)
                for child in measure if _clock(child)]
    clock_matches = all(canonical_clock(before.findall('part')[pi - 1].findall('measure')[mi - 1]) ==
                        canonical_clock(canonical_tree.findall('part')[pi - 1].findall('measure')[mi - 1])
                        for pi, mi in affected)
    roles = [(pi, mi, n.findtext('staff', '1'), n.findtext('voice', '1'))
             for pi, p in enumerate(before.findall('part'), 1)
             for mi, m in enumerate(p.findall('measure'), 1) for n in m.findall('note')]
    if new_native['chord_flag_changes'] and clock_matches and len(old_nodes) == len(canonical_notes) and roles == [
            (o['part'], o['measure'], o['staff'], o['voice']) for o in new_rows] and all(
            note_identity_fields(a) == note_identity_fields(b) for a, b in zip(old_nodes, canonical_notes)):
        return before, {'changes': [], 'new_notes': [], 'combined_native_owners': new_rows,
                        'source_proved_repeated_application': True,
                        'historical_geometry_or_candidate_used': False,
                        'inputs': [{'path': str(p), 'sha256': sha(p)} for p in [candidate, segmentation,
                                   case / 'source.png', case / 'source.reading.json', case / 'layout.json', case / 'source.musicxml']],
                        'manual_transcription_used': False, 'whole_score_accuracy_verified': False}
    # This also verifies existing tremolo changes against the original source.
    checked, _ = checked_previous(case, candidate)
    assert E.tostring(checked) == E.tostring(before)
    assert len(old_nodes) == len(old_rows)
    old_map = {r['identity']: (n, r) for n, r in zip(old_nodes, old_rows)}
    assert len(old_map) == len(old_nodes)
    new_ids = {r['identity'] for r in new_rows}
    assert len(new_ids) == len(new_rows)
    assert set(old_map) <= new_ids, 'Native chord decision removed an existing source event'
    newly_emitted = [r for r in new_rows if r['identity'] not in old_map]
    try:
        new_proofs = validate_new(case, segmentation, newly_emitted, old_nodes, old_rows, gray)
    except MissingNewNoteEvidence as error:
        return before, {'changes': [], 'new_notes': [],
                        'review': [{'reason': str(error), 'native_chord_delta_withheld': True}],
                        'chord_plan': new_native['chord_plan'],
                        'all_original_pitches_lyrics_and_source_order_preserved': True,
                        'historical_geometry_or_candidate_used': False,
                        'manual_transcription_used': False,
                        'inputs': [{'path': str(p), 'sha256': sha(p)} for p in [candidate, segmentation,
                                   case / 'source.png', case / 'source.reading.json', case / 'layout.json', case / 'source.musicxml']],
                        'whole_score_accuracy_verified': False}
    proof_map = {tuple(p['identity']): p for p in new_proofs}
    result = copy.deepcopy(before)
    changes = []
    new_notes = []
    for pi, (oldpart, newpart, part) in enumerate(zip(old_tree.findall('part'), new_tree.findall('part'), result.findall('part')), 1):
        for mi, (oldm, newm, current) in enumerate(zip(oldpart.findall('measure'), newpart.findall('measure'), part.findall('measure')), 1):
            if canonical(oldm) == canonical(newm):
                continue
            assert _nonclock(current) == _nonclock(oldm) == _nonclock(newm), 'Current context/expressions overlap native chord rewrite'
            source_rows = [r for r in new_rows if r['part'] == pi and r['measure'] == mi]
            assert len(source_rows) == len(newm.findall('note'))
            rewritten = copy.deepcopy(newm)
            old_context = iter([n for n in current if not _clock(n)])
            at_note = iter(source_rows)
            existing_changed = []
            for index, node in enumerate(list(rewritten)):
                if node.tag == 'note':
                    owner = next(at_note)
                    identity = owner['identity']
                    if identity in old_map:
                        previous, old_owner = old_map[identity]
                        replacement = _aux(previous, node)
                        if canonical(replacement) != canonical(previous):
                            existing_changed.append({'identity': list(identity), 'old_ordinal': old_owner['ordinal']})
                    else:
                        assert identity in proof_map
                        replacement = copy.deepcopy(node)
                        new_notes.append({'node': replacement, 'identity': list(identity), 'source_proof': proof_map[identity]})
                    rewritten.remove(node)
                    rewritten.insert(index, replacement)
                elif not _clock(node):
                    rewritten.remove(node)
                    rewritten.insert(index, copy.deepcopy(next(old_context)))
            position = list(part).index(current)
            part.remove(current)
            part.insert(position, rewritten)
            changes.append({'part': pi, 'measure': mi, 'old_measure_xml': E.tostring(current, encoding='unicode'),
                            'native_source_chord_changes': new_native['chord_flag_changes'],
                            'existing_changed_nodes': existing_changed})
    result_nodes = result.findall('.//note')
    assert len(result_nodes) == len(new_rows)
    lineage = [{'ordinal': i, 'source_identity': list(owner['identity']),
                'old_ordinal': old_map[owner['identity']][1]['ordinal']
                               if owner['identity'] in old_map else None}
               for i, owner in enumerate(new_rows)]
    new_records = [{'ordinal': result_nodes.index(n['node']), 'identity': n['identity'],
                    'source_proof': n['source_proof']} for n in new_notes]
    assert [E.tostring(n) for n in before.findall('.//lyric')] == [E.tostring(n) for n in result.findall('.//lyric')]
    skipped = {r['ordinal'] for r in new_records}
    retained = [n for i, n in enumerate(result_nodes) if i not in skipped]
    assert [canonical(n.find('pitch')) if n.find('pitch') is not None else None for n in old_nodes] == [canonical(n.find('pitch')) if n.find('pitch') is not None else None for n in retained]
    restore = copy.deepcopy(result)
    for change in changes:
        part = restore.findall('part')[change['part'] - 1]
        current = part.findall('measure')[change['measure'] - 1]
        at = list(part).index(current)
        part.remove(current)
        part.insert(at, E.fromstring(change['old_measure_xml']))
    assert canonical(restore) == canonical(before)
    return result, {'changes': changes, 'new_notes': new_records,
                    'lineage': lineage,
                    'chord_plan': new_native['chord_plan'],
                    'combined_native_owners': new_rows,
                    'all_original_pitches_lyrics_and_source_order_preserved': True,
                    'all_content_outside_source_measures_exact': True,
                    'historical_geometry_or_candidate_used': False,
                    'manual_transcription_used': False,
                    'inputs': [{'path': str(p), 'sha256': sha(p)} for p in [candidate, segmentation,
                               case / 'source.png', case / 'source.reading.json', case / 'layout.json', case / 'source.musicxml']],
                    'whole_score_accuracy_verified': False}
