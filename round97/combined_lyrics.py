"""Attach source OCR to current combined native music identities."""
import copy
import hashlib
import inspect
import json
import sys
import types
from pathlib import Path
from xml.etree import ElementTree as E

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round96'), str(ROOT / 'round93'), str(ROOT / 'round77'),
                str(ROOT / 'round84'), str(ROOT / 'round73')]
from native_music import write_case as combined_native, new_body_plan, sha
from chord_export import canonical, note_identity_fields
from source_tremolo_export import plan as tremolo_plan, repair as tremolo_repair
from source_staff_context import repair as staff_context
from copisteria_replay import reading
from source_positions import refine_row
import glyph_scope_lyrics as scoped_previous


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def same_glyph(a, b):
    return all(a[k] == b[k] for k in ['box', 'ink_pixels', 'width', 'height'])


def musical_content(root):
    result = copy.deepcopy(root)
    for note in result.findall('.//note'):
        for child in list(note):
            if child.tag in ['pitch', 'accidental', 'lyric']:
                note.remove(child)
    return canonical(result)


def attach(case, candidate, geometry, systems, rows, gray=None):
    case, candidate, geometry, systems, rows = map(Path, [case, candidate, geometry, systems, rows])
    if gray is None:
        gray = cv2.imread(str(case / 'source.png'), 0)
    # Source inference is replayed from this case's own pixels/readings and
    # supplied independent geometry. Actual glyph erasure is checked below;
    # it must never change the preserved original source identity vector.
    native = combined_native(case, geometry)
    owners = native['native_notes']
    baseline = E.fromstring(native['candidate_xml'])
    adapted = [{**{k: o[k] for k in ['part', 'measure', 'staff', 'voice']},
                'proof': None if o['source_proof'] is None else {
                    'symbol_index': o['source_proof']['symbol_index'],
                    'source_staff_index': o['source_proof']['source_staff']}}
               for o in owners]
    baseline, tremolos = tremolo_repair(baseline, adapted, tremolo_plan(case))
    baseline, context = staff_context(baseline, reading(case))
    actual = E.parse(candidate).getroot()
    assert musical_content(actual) == musical_content(baseline), 'Current combined source rhythm/context/voice differs'
    native = {**native, 'candidate_xml': E.tostring(baseline, encoding='unicode')}
    notes = actual.findall('.//note')
    assert len(notes) == len(owners)
    roles = [(pi, mi, n.findtext('staff', '1'), n.findtext('voice', '1'))
             for pi, part in enumerate(actual.findall('part'), 1)
             for mi, measure in enumerate(part.findall('measure'), 1) for n in measure.findall('note')]
    assert roles == [(o['part'], o['measure'], o['staff'], o['voice']) for o in owners]
    source_sha = sha(case / 'source.png')
    segmentation = load(geometry)
    raw_views = {}
    extra_inputs = {}
    source = scoped_previous.owning
    grouped_head_proofs = {}

    def actual_head(anchor, unit):
        direct = scoped_previous._actual_head(gray, anchor, segmentation, unit)
        if direct is not None:
            return direct
        symbol = anchor['source_symbol']
        if symbol not in grouped_head_proofs:
            body_plan = new_body_plan(case, geometry, {symbol}, gray)
            options = [(p, b) for p in body_plan['proposals'] for b in p['bodies']
                       if b['symbol'] == symbol and len(p['bodies']) >= 2]
            found = None
            if len(options) == 1:
                group, body = options[0]
                boxes = []
                for other in group['bodies']:
                    x, y = other['head']['center']
                    w, h = other['head']['size']
                    boxes.append([x - w / 2, y - h / 2, x + w / 2, y + h / 2])
                union = [min(b[0] for b in boxes), min(b[1] for b in boxes),
                         max(b[2] for b in boxes), max(b[3] for b in boxes)]
                center = np.asarray([(union[0] + union[2]) / 2, (union[1] + union[3]) / 2])
                independent = []
                for index, region in enumerate(segmentation['heads']):
                    x, y = region['center']
                    w, h = region['size']
                    if np.linalg.norm(np.asarray([x, y]) - center) >= .4 * unit:
                        continue
                    region_box = [x - w / 2, y - h / 2, x + w / 2, y + h / 2]
                    coverage = []
                    for box in boxes:
                        area = max(0, min(box[2], region_box[2]) - max(box[0], region_box[0])) * max(
                            0, min(box[3], region_box[3]) - max(box[1], region_box[1]))
                        coverage.append(area / ((box[2] - box[0]) * (box[3] - box[1])))
                    if min(coverage) >= .35:
                        independent.append({'id': index, 'region': region, 'source_body_coverage': coverage})
                if len(independent) == 1:
                    found = {'basis': 'independent_merged_region_spans_multiple_actual_common_stem_bodies',
                             'independent_group': independent[0], 'source_group': group,
                             'selected_source_body': body, 'source_pixels_not_modified': True,
                             'individual_head_distance_gate_unchanged': True}
            grouped_head_proofs[symbol] = found
        return grouped_head_proofs[symbol]

    def characters(row):
        result = source.characters(row)
        for token in result:
            token['combined_source_row_id'] = row['row_id']
            token['combined_source_row'] = row
        return result

    def cross_view(char):
        row = char['combined_source_row']
        observations = []
        original = char['source_glyph_proof']
        for label in ['mobile_view', 'server_view']:
            view = row.get(label)
            if not view:
                return None
            path = Path(view['view']).with_name('row.json')
            if str(path) not in raw_views:
                raw = load(path)
                assert raw['spacing_view']['source_sha256'] == source_sha
                raw_views[str(path)] = refine_row(raw, gray)
                extra_inputs[str(path)] = sha(path)
            raw = raw_views[str(path)]
            matches = [c for segment in raw['segments'] for c in segment['characters']
                       if c.get('source_glyph_proof') and same_glyph(c['source_glyph_proof'], original)]
            if len(matches) != 1 or matches[0]['text'] != char['text'] or matches[0]['confidence'] < .4:
                return None
            observations.append({'view': label, 'raw': str(path),
                                 'text': matches[0]['text'], 'score': matches[0]['confidence'],
                                 'source_box': original['box']})
        if max(o['score'] for o in observations) < .9:
            return None
        return {'observations': observations, 'same_source_related_models_not_independent': True,
                'scores_not_calibrated_probabilities': True, 'original_score_unchanged': char['confidence']}

    def assign(tokens, anchors, unit, events):
        accepted, rejected = source.assign(tokens, anchors, unit, events)
        retained = []
        for match in accepted:
            char, anchor = match['character'], match['note']
            rowid = char['combined_source_row_id']
            # Retain all old source-glyph identities, including associations
            # made by the parenthesized onset and separate visual-support stages.
            conflict = False
            already = False
            for ordinal, (node, owner) in enumerate(zip(notes, owners)):
                proof = owner.get('source_proof')
                if proof is None:
                    continue
                for lyric in node.findall('lyric'):
                    payload = json.dumps([source_sha, rowid, char['box'],
                                          proof['symbol_index'], lyric.get('number', '1')], sort_keys=True)
                    identifier = 'source-page-lyric-' + hashlib.sha256(payload.encode()).hexdigest()[:20]
                    if lyric.get('id') == identifier:
                        if ordinal == anchor['ordinal']:
                            already = True
                        else:
                            conflict = True
            if conflict:
                rejected.append({'character': char, 'reason': 'same_source_glyph_already_bound_to_different_attack'})
                continue
            if not already:
                head = actual_head(anchor, unit)
                if head is None:
                    rejected.append({'character': char, 'reason': 'new_post_insert_lyric_requires_actual_independent_head'})
                    continue
                proof = cross_view(char)
                if proof is None:
                    rejected.append({'character': char, 'reason': 'new_post_insert_lyric_cross_view_not_confirmed'})
                    continue
                match['note'] = {**anchor, 'actual_head_proof': head,
                                 'new_lyric_cross_view_proof': proof}
            retained.append(match)
        return retained, rejected

    owning_source = inspect.getsource(source.attach)
    assertion = "assert len(existing) == 1 and existing[0].get('id') == identifier and existing[0].findtext('text') == char['syllable_text']"
    assert owning_source.count(assertion) == 1
    owning_source = owning_source.replace(assertion, """if not (len(existing) == 1 and existing[0].get('id') == identifier and existing[0].findtext('text') == char['syllable_text']):
                    review.append({'row_id': row['row_id'], 'text': char['text'], 'reason': 'existing_target_lyric_conflict_preserved'})""")
    namespace = {**source.attach.__globals__, 'nonpitch': note_identity_fields}
    exec(compile(owning_source, '<combined-native-source-lyrics97>', 'exec'), namespace)
    proxy = types.SimpleNamespace(**vars(source))
    proxy.attach = namespace['attach']
    proxy.write_case = lambda *a, **kw: native
    proxy.characters = characters
    proxy.assign = assign
    scoped = types.FunctionType(scoped_previous.attach.__code__,
        {**scoped_previous.attach.__globals__, 'owning': proxy}, scoped_previous.attach.__name__,
        scoped_previous.attach.__defaults__)
    result, audit = scoped(case, candidate, geometry, systems, rows, gray=gray)
    audit['inputs'].extend({'path': p, 'sha256': digest} for p, digest in extra_inputs.items())
    assert all(sha(p) == digest for p, digest in extra_inputs.items())
    audit['combined_native_owners'] = owners
    audit['source_note_count'] = len(owners)
    audit['combined_tremolo_pairs'] = len(tremolos)
    audit['source_context_changes'] = context
    audit['original_ocr_scores_unchanged'] = True
    audit['historical_candidate_or_source_provenance_used'] = False
    return result, audit
