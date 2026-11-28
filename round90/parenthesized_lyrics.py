"""Associate whole printed parenthesized lyric groups to source attacks."""
import copy
import collections
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / p) for p in ['round89', 'round86', 'round84', 'round78',
                                      'round77', 'round76', 'round75', 'round73', 'round72', 'scripts']]
from native_whole_seconds import write_case
from copisteria_replay import reading
from copisteria import write
from source_lyrics import nonpitch
from lyric_characters import characters
from source_lyric_export import physical_roles
from source_glyph_groups import glyph_groups
from octave_lines import staff_lines

load = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _roles(rd):
    result = {}
    plans = write._plan_parts(rd)
    for system, mapping in enumerate(write._align_systems(rd, plans)):
        for pi, plan in enumerate(plans, 1):
            for slot in plan.staves:
                source = mapping.get(slot)
                if source is not None:
                    result[source] = {'part': pi, 'system': system, 'grandstaff': len(plan.staves) == 2}
    return result


def _actual_head(gray, anchor, seg, unit):
    box = anchor['source_box']
    center = [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]
    heads = [(i, h) for i, h in enumerate(seg['heads'])
             if np.linalg.norm(np.asarray(h['center']) - center) < .4 * unit]
    if len(heads) != 1:
        return None
    xa, ya, xb, yb = [round(v) for v in box]
    if min(xa, ya) < 0 or xb > gray.shape[1] or yb > gray.shape[0] or xb <= xa or yb <= ya:
        return None
    support = float(np.mean(gray[ya:yb, xa:xb] < 140))
    if support < .2:
        return None
    return {'independent_head_id': heads[0][0], 'independent_head': heads[0][1],
            'actual_box_ink_fraction': support, 'source_pixels_not_modified': True}


def _unique_attack(char, groups, candidates, notes, seg, gray, unit):
    proof = char.get('source_glyph_proof')
    if not proof or char['confidence'] < .85:
        return None
    glyphs = [g for g in groups if all(g[k] == proof[k] for k in ['box', 'ink_pixels', 'width', 'height'])]
    if len(glyphs) != 1:
        return None
    glyph = glyphs[0]
    pair = glyph.get('paired_parenthesis_projection_separation')
    if pair is None or char.get('source_cross_view_support', {}).get('text') != char['text']:
        return None
    left, right = pair['left']['source_x_bounds'], pair['right']['source_x_bounds']
    if not left[1] < glyph['box'][0] < glyph['box'][2] < right[0]:
        return None
    # Compare the actual printed group footprint against source noteheads.
    # A head must overlap the group's span by at least one quarter of its
    # physical width. No OCR coordinate or note coordinate is shifted.
    eligible, grace = [], []
    for anchor in candidates:
        node = notes[anchor['ordinal']]
        b = anchor['source_box']
        overlap = max(0, min(b[2], right[1]) - max(b[0], left[0])) / (b[2] - b[0])
        if overlap < .25:
            continue
        if node.find('grace') is not None:
            grace.append(anchor['ordinal'])
            continue
        if node.find('chord') is not None or any(t.get('type') == 'stop' for t in node.findall('tie')):
            continue
        head = _actual_head(gray, anchor, seg, unit)
        if head is not None:
            eligible.append((anchor, head))
    if len(eligible) != 1:
        return None
    anchor, head = eligible[0]
    return anchor, {'actual_glyph': glyph, 'actual_paired_brackets': pair,
                    'printed_group_x_bounds': [left[0], right[1]], 'actual_head': head,
                    'unique_timed_principal_attack': True, 'grace_head_ordinals_in_group': grace,
                    'source_coordinates_unchanged': True,
                    'scope': 'syllable onset only; complete melisma span not inferred'}


def attach(case, candidate, geometry, systems, rows, gray=None):
    case, candidate, geometry, systems, rows = map(Path, [case, candidate, geometry, systems, rows])
    paths = [case / 'source.png', case / 'source.musicxml', case / 'layout.json',
             case / 'source.reading.json', candidate, geometry, systems, rows]
    frozen = [{'path': str(p.resolve()), 'sha256': sha(p)} for p in paths]
    data, seg = load(rows), load(geometry)
    assert data['source']['sha256'] == sha(case / 'source.png')
    root = E.parse(candidate).getroot()
    old = copy.deepcopy(root)
    notes = root.findall('.//note')
    native = write_case(case)
    assert len(notes) == len(native['native_notes'])
    baseline = E.fromstring(native['candidate_xml']).findall('.//note')
    assert [nonpitch(n) for n in notes] == [nonpitch(n) for n in baseline]
    rd = reading(case)
    native_roles, independent = _roles(rd), physical_roles(seg, load(systems))
    anchors = collections.defaultdict(list)
    for ordinal, (node, owner) in enumerate(zip(notes, native['native_notes'])):
        proof = owner.get('source_proof')
        if node.find('pitch') is None or not proof or not proof.get('source_box'):
            continue
        si = proof['source_staff']
        if native_roles.get(si, {}).get('grandstaff', True):
            continue
        assert owner['part'] == native_roles[si]['part']
        anchors[si].append({'ordinal': ordinal, 'source_box': proof['source_box'],
                            'source_symbol': proof['symbol_index'], 'source_staff': si,
                            'part': owner['part'], 'measure': owner['measure'],
                            'voice': owner['voice'], 'staff': owner['staff']})
    if gray is None:
        gray = cv2.imread(str(case / 'source.png'), 0)
    counts = collections.Counter()
    additions, review = [], []
    for row in data['rows']:
        chars = characters(row)
        if not chars:
            continue
        physical = row['staff_index']
        ys = staff_lines(seg['staffs'][physical], (row['box'][0] + row['box'][2]) / 2)
        matches = [i for i, s in enumerate(rd.layout.staves)
                   if max(abs(s.y0 - ys[0]), abs(s.y1 - ys[-1])) < .5 * row['unit']]
        role = independent.get(physical)
        if not role or role['grandstaff'] or len(matches) != 1 or native_roles.get(matches[0], {}).get('grandstaff', True):
            continue
        si = matches[0]
        counts[si] += 1
        verse = str(counts[si])
        # Tight OCR font bands can trim a bracket's top pixel. Re-measure
        # the complete preserved source crop, including its original margins;
        # the character body must still match the original glyph exactly.
        complete = {**row, 'top': row['box'][1], 'bottom': row['box'][3]}
        groups = glyph_groups(gray, complete)
        for char in chars:
            choice = _unique_attack(char, groups, anchors.get(si, []), notes, seg, gray, row['unit'])
            if choice is None:
                continue
            anchor, proof = choice
            proof['complete_source_crop'] = row['box']
            left, right = proof['printed_group_x_bounds']
            others = [c for c in chars if c is not char and
                      left <= float(np.mean(np.asarray(c['box'])[:, 0])) <= right]
            if others:
                review.append({'row_id': row['row_id'], 'text': char['text'], 'reason': 'multiple_lyric_characters_in_printed_group'})
                continue
            ordinal = anchor['ordinal']
            previous_bindings = []
            for other_anchor in anchors.get(si, []):
                payload = json.dumps([sha(case / 'source.png'), row['row_id'], char['box'],
                                      other_anchor['source_symbol'], verse], sort_keys=True)
                prior_id = 'source-page-lyric-' + hashlib.sha256(payload.encode()).hexdigest()[:20]
                if any(l.get('id') == prior_id for l in notes[other_anchor['ordinal']].findall('lyric')):
                    previous_bindings.append(other_anchor['ordinal'])
            if any(i != ordinal for i in previous_bindings):
                review.append({'row_id': row['row_id'], 'text': char['text'],
                               'reason': 'same_source_glyph_already_bound_to_different_attack',
                               'prior_ordinals': previous_bindings})
                continue
            existing = [l for l in notes[ordinal].findall('lyric') if l.get('number', '1') == verse]
            if existing:
                if len(existing) != 1 or existing[0].findtext('text') != char['syllable_text']:
                    review.append({'row_id': row['row_id'], 'text': char['text'], 'reason': 'existing_different_syllable_at_principal_attack'})
                continue
            identity = json.dumps([sha(case / 'source.png'), row['row_id'], char['box'],
                                   anchor['source_symbol'], verse], sort_keys=True)
            identifier = 'source-parenthesized-lyric-' + hashlib.sha256(identity.encode()).hexdigest()[:20]
            lyric = E.SubElement(notes[ordinal], 'lyric', {'id': identifier, 'number': verse, 'placement': 'below'})
            E.SubElement(lyric, 'syllabic').text = 'single'
            E.SubElement(lyric, 'text').text = char['syllable_text']
            additions.append({**anchor, 'id': identifier, 'text': char['syllable_text'], 'verse': verse,
                              'source_row_id': row['row_id'], 'source_box': char['box'],
                              'ocr_score': char['confidence'], 'source_proof': proof})
    restored = copy.deepcopy(root)
    ids = {a['id'] for a in additions}
    for node in restored.findall('.//note'):
        for lyric in node.findall('lyric'):
            if lyric.get('id') in ids:
                node.remove(lyric)
    assert E.tostring(restored) == E.tostring(old)
    assert all(sha(Path(r['path'])) == r['sha256'] for r in frozen)
    return root, {'additions': additions, 'review': review, 'inputs': frozen,
                  'all_existing_music_context_and_lyrics_exact': True,
                  'source_only_current_native_identity': True, 'reference_used': False,
                  'complete_melisma_span_verified': False, 'full_lyric_accuracy_verified': False}
