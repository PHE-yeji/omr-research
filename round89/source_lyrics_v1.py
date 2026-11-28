"""Attach local source glyphs to current native page events."""
import collections
import copy
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / p) for p in ['round88', 'round86', 'round84', 'round78', 'round77',
                                      'round76', 'round75', 'round73', 'round72', 'scripts']]
from native_whole_seconds import write_case
from copisteria_replay import reading
from copisteria import write
from source_lyric_export import physical_roles
from source_polyphonic_lyric_order import assign
from source_lyric_characters import characters
from source_glyph_groups import glyph_groups
from copisteria_lyrics_chord_attacks import coalesce
from octave_lines import staff_lines
from xml_events import analyze

load = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def nonpitch(node):
    node = copy.deepcopy(node)
    for child in list(node):
        if child.tag in ['pitch', 'accidental', 'lyric']:
            node.remove(child)
    return E.tostring(node)


def attach(case, candidate, geometry, systems, rows, gray=None):
    case, candidate, geometry, systems, rows = map(Path, [case, candidate, geometry, systems, rows])
    inputs = [case / 'source.png', case / 'source.musicxml', case / 'layout.json',
              case / 'source.reading.json', candidate, geometry, systems, rows]
    frozen = [{'path': str(p.resolve()), 'sha256': sha(p)} for p in inputs]
    data, seg = load(rows), load(geometry)
    assert data['source']['sha256'] == sha(case / 'source.png')
    root = E.parse(candidate).getroot()
    before = copy.deepcopy(root)
    notes = root.findall('.//note')
    native = write_case(case)
    owners = native['native_notes']
    baseline = E.fromstring(native['candidate_xml']).findall('.//note')
    assert len(notes) == len(owners) == len(baseline)
    assert [nonpitch(n) for n in notes] == [nonpitch(n) for n in baseline], 'Candidate source events differ'
    events = analyze(candidate)[1]
    assert len(events) == len(notes)
    rd = reading(case)
    roles = {}
    plans = write._plan_parts(rd)
    for system, mapping in enumerate(write._align_systems(rd, plans)):
        for pi, part in enumerate(plans, 1):
            for slot in part.staves:
                if mapping.get(slot) is not None:
                    roles[mapping[slot]] = {'part': pi, 'grandstaff': len(part.staves) == 2, 'system': system}
    independent_roles = physical_roles(seg, load(systems))
    anchors = collections.defaultdict(list)
    for ordinal, (node, owner) in enumerate(zip(notes, owners)):
        proof = owner.get('source_proof')
        if node.find('pitch') is None or node.find('grace') is not None or proof is None:
            continue
        si = proof['source_staff']
        role = roles.get(si)
        if not role or role['grandstaff']:
            continue
        assert owner['part'] == role['part']
        x0, y0, x1, y1 = proof['source_box']
        anchors[si].append({'ordinal': ordinal, 'x': (x0 + x1) / 2, 'source_staff': si,
                            'source_symbol': proof['symbol_index'], 'source_box': proof['source_box'],
                            'part': owner['part'], 'measure': owner['measure'], 'staff': owner['staff'],
                            'voice': owner['voice'], 'head_center': [(x0 + x1) / 2, (y0 + y1) / 2],
                            'tie_stop_retained': any(t.get('type') == 'stop' for t in node.findall('tie'))})
    if gray is None:
        gray = cv2.imread(str(case / 'source.png'), 0)
    verse_counts = collections.Counter()
    additions, review = [], []
    for row in data['rows']:
        chars = characters(row)
        if not chars:
            continue
        si = row['staff_index']
        ys = staff_lines(seg['staffs'][si], (row['box'][0] + row['box'][2]) / 2)
        matching = [i for i, staff in enumerate(rd.layout.staves)
                    if max(abs(staff.y0 - ys[0]), abs(staff.y1 - ys[-1])) < .5 * row['unit']]
        role = independent_roles.get(si)
        if not role or role['grandstaff'] or len(matching) != 1 or roles.get(matching[0], {}).get('grandstaff', True):
            review.append({'row_id': row['row_id'], 'reason': 'independent_single_vocal_staff_role_not_confirmed'})
            continue
        native_staff = matching[0]
        verse_counts[native_staff] += 1
        verse = str(verse_counts[native_staff])
        actual = glyph_groups(gray, row)
        eligible = []
        for char in chars:
            proof = char.get('source_glyph_proof')
            valid = proof and any(all(proof[k] == g[k] for k in ['box', 'ink_pixels', 'height', 'width']) for g in actual)
            if not valid or char['confidence'] < .85:
                review.append({'row_id': row['row_id'], 'text': char['text'], 'reason': 'actual_glyph_or_ocr_score_not_confirmed'})
                continue
            if proof['height'] / proof['width'] < .25 and not char.get('source_horizontal_text_support'):
                review.append({'row_id': row['row_id'], 'text': char['text'], 'reason': 'horizontal_stroke_not_proved_text'})
                continue
            eligible.append(char)
        prepared = coalesce(anchors.get(native_staff, []), notes, events, row['unit'])
        accepted, rejected = assign(eligible, prepared, row['unit'], events)
        review.extend({'row_id': row['row_id'], 'text': r['character']['text'], 'reason': r['reason']} for r in rejected)
        for match in accepted:
            char, anchor = match['character'], match['note']
            if anchor['tie_stop_retained'] and match['distance_spaces'] > .45:
                review.append({'row_id': row['row_id'], 'text': char['text'], 'reason': 'tied_note_glyph_alignment_not_tight'})
                continue
            identity = json.dumps([sha(case / 'source.png'), row['row_id'], char['box'], anchor['source_symbol'], verse], sort_keys=True)
            identifier = 'source-page-lyric-' + hashlib.sha256(identity.encode()).hexdigest()[:20]
            node = notes[anchor['ordinal']]
            existing = [l for l in node.findall('lyric') if l.get('number', '1') == verse]
            if existing:
                assert len(existing) == 1 and existing[0].get('id') == identifier and existing[0].findtext('text') == char['syllable_text']
                continue
            lyric = E.SubElement(node, 'lyric', {'id': identifier, 'number': verse, 'placement': 'below'})
            E.SubElement(lyric, 'syllabic').text = 'single'
            E.SubElement(lyric, 'text').text = char['syllable_text']
            additions.append({'id': identifier, 'text': char['syllable_text'], 'verse': verse,
                              'source_staff': native_staff, 'part': anchor['part'], 'staff': anchor['staff'],
                              'voice': anchor['voice'], 'measure': anchor['measure'], 'ordinal': anchor['ordinal'],
                              'source_symbol': anchor['source_symbol'], 'source_row_id': row['row_id'],
                              'source_box': char['box'], 'source_glyph_proof': char['source_glyph_proof'],
                              'ocr_score': char['confidence'], 'distance_spaces': match['distance_spaces'],
                              'assignment_margin': match['assignment_margin'], 'source_note': anchor})
    restored = copy.deepcopy(root)
    identifiers = {a['id'] for a in additions}
    for node in restored.findall('.//note'):
        for lyric in node.findall('lyric'):
            if lyric.get('id') in identifiers:
                node.remove(lyric)
    assert E.tostring(restored) == E.tostring(before)
    assert all(sha(r['path']) == r['sha256'] for r in frozen)
    return root, {'additions': additions, 'review': review, 'inputs': frozen,
                  'all_existing_music_and_context_exact': True, 'existing_lyrics_preserved': True,
                  'historical_candidates_or_provenance_used': False, 'manual_transcription_used': False,
                  'full_lyric_accuracy_verified': False, 'melisma_and_role_completeness_verified': False}
