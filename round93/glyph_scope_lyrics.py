"""Complete original crop glyph verification; sealed inputs remain unchanged."""
import copy
import hashlib
import json
import sys
import types
from pathlib import Path
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round89'))
import source_lyrics as owning
sys.path.insert(0, str(ROOT / 'round90'))
from parenthesized_lyrics import _actual_head


def attach(*args, **kwargs):
    import cv2
    case = Path(args[0])
    gray = kwargs.get('gray')
    if gray is None:
        gray = cv2.imread(str(case / 'source.png'), 0)
    measures = []
    reviews = []
    segmentation = owning.load(args[2])
    existing_notes = E.parse(args[1]).getroot().findall('.//note')
    source_sha = owning.sha(case / 'source.png')
    native_notes = []

    def write_case(*arguments, **options):
        data = owning.write_case(*arguments, **options)
        native_notes[:] = data['native_notes']
        return data

    def groups(row):
        original = owning.glyph_groups(gray, row)
        full = copy.deepcopy(row)
        full['top'], full['bottom'] = row['box'][1], row['box'][3]
        complete = owning.glyph_groups(gray, full)
        return original, complete

    def equal(a, b):
        return all(a[k] == b[k] for k in ['box', 'ink_pixels', 'height', 'width'])

    def overlap(a, b):
        ax, ay, az, aw = a['box']
        bx, by, bz, bw = b['box']
        intersection = max(0, min(az, bz) - max(ax, bx)) * max(0, min(aw, bw) - max(ay, by))
        denominator = min((az - ax) * (aw - ay), (bz - bx) * (bw - by))
        return intersection / denominator if denominator > 0 else 0

    def actual_groups(image, row):
        original, complete = groups(row)
        return original + [g for g in complete if not any(equal(g, o) for o in original)]

    def characters(row):
        tokens = owning.characters(row)
        original, complete = groups(row)
        accepted = []
        for token in tokens:
            proof = token.get('source_glyph_proof')
            if not proof or any(equal(proof, g) for g in original):
                accepted.append(token)
                continue
            matches = [g for g in complete if equal(proof, g)]
            if len(matches) != 1:
                accepted.append(token)  # owning stage retains its rejection
                continue
            competing = [other for other in tokens if other is not token
                         and other.get('source_glyph_proof')
                         and any(equal(other['source_glyph_proof'], g) for g in original)
                         and overlap(proof, other['source_glyph_proof']) >= .5]
            if competing:
                reviews.append({'row_id': row['row_id'], 'text': token['text'],
                                'source_box': proof['box'],
                                'reason': 'full_crop_glyph_overlaps_existing_font_band_candidate'})
                continue
            measures.append({'row_id': row['row_id'], 'text': token['text'],
                             'source_box': proof['box'],
                             'complete_crop': [row['box'][1], row['box'][3]],
                             'source_ink_exact': True,
                             'ocr_confidence_unchanged': token['confidence']})
            token['source_complete_crop_scope'] = {'row_id': row['row_id'],
                                                   'source_ink_exact': True}
            accepted.append(token)
        return accepted

    def assign(tokens, anchors, unit, events):
        accepted, rejected = owning.assign(tokens, anchors, unit, events)
        retained = []
        for match in accepted:
            scope = match['character'].get('source_complete_crop_scope')
            if scope:
                char = match['character']
                conflict = False
                for ordinal, (node, owner) in enumerate(zip(existing_notes, native_notes)):
                    proof = owner.get('source_proof')
                    if proof is None or ordinal == match['note']['ordinal']:
                        continue
                    for lyric in node.findall('lyric'):
                        payload = json.dumps([source_sha, scope['row_id'], char['box'],
                                              proof['symbol_index'], lyric.get('number', '1')], sort_keys=True)
                        identity = 'source-page-lyric-' + hashlib.sha256(payload.encode()).hexdigest()[:20]
                        if lyric.get('id') == identity:
                            conflict = True
                            break
                    if conflict:
                        break
                if conflict:
                    rejected.append({'character': char,
                                     'reason': 'same_source_glyph_already_bound_to_different_attack'})
                    continue
                head = _actual_head(gray, match['note'], segmentation, unit)
                if head is None:
                    rejected.append({'character': match['character'],
                                     'reason': 'complete_crop_recovery_requires_actual_independent_head'})
                    continue
                match['note'] = {**match['note'], 'actual_head_proof': head}
            retained.append(match)
        return retained, rejected

    namespace = {**owning.attach.__globals__, 'glyph_groups': actual_groups,
                 'characters': characters, 'assign': assign, 'write_case': write_case}
    private = types.FunctionType(owning.attach.__code__, namespace,
                                 owning.attach.__name__, owning.attach.__defaults__)
    root, audit = private(*args, **kwargs)
    audit['glyph_scope_verifications'] = measures
    audit['review'].extend(reviews)
    audit['glyph_scope_rule'] = 'exact_original_complete_crop_ink_with_overlapping_source_candidate_guard'
    return root, audit
