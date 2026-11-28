import copy
import hashlib
import inspect
import json
import sys
import types
from pathlib import Path
from xml.etree import ElementTree as E

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round93'))
import glyph_scope_lyrics as previous
from uncompressed_rows import supports, load, sha


def attach(case, candidate, geometry, systems, rows, evidence, gray=None):
    data = load(rows)
    assert evidence['source_rows_sha256'] == sha(rows)
    if gray is None:
        gray = cv2.imread(str(Path(case) / 'source.png'), 0)
    selected = {}
    raw_inputs = []
    for entry in evidence['rows']:
        assert sha(entry['raw']) == entry['raw_sha256']
        matches = [r for r in data['rows'] if r['row_id'] == entry['row_id']]
        assert len(matches) == 1
        raw = load(entry['raw'])
        accepted = supports(matches[0], raw, gray)
        selected[entry['row_id']] = accepted
        raw_inputs.append({'path': entry['raw'], 'sha256': entry['raw_sha256']})

    owning = previous.owning
    existing_notes = E.parse(candidate).getroot().findall('.//note')
    native_notes = []
    segmentation = load(geometry)
    source_sha = sha(Path(case) / 'source.png')

    def write_case(*arguments, **options):
        data = owning.write_case(*arguments, **options)
        native_notes[:] = data['native_notes']
        return data

    def characters(row):
        result = owning.characters(row)
        for token in result:
            matches = [p for p in selected.get(row['row_id'], [])
                       if p['original_text'] == token['text'] and p['original_box'] == token['box']]
            if len(matches) == 1:
                token['source_uncompressed_visual_support'] = matches[0]
                token['source_uncompressed_row_id'] = row['row_id']
                token['source_original_glyph_proof'] = token.get('source_glyph_proof')
                token['source_glyph_proof'] = copy.deepcopy(matches[0]['source_glyph_proof'])
                # The old source character box, original confidence, x and
                # identity remain intact. The full-glyph proof is separate.
        return result

    def assign(tokens, anchors, unit, events):
        accepted, rejected = owning.assign(tokens, anchors, unit, events)
        retained = []
        for match in accepted:
            char = match['character']
            if char.get('source_uncompressed_visual_support'):
                head = previous._actual_head(gray, match['note'], segmentation, unit)
                if head is None:
                    rejected.append({'character': char, 'reason': 'uncompressed_support_requires_actual_independent_head'})
                    continue
                conflict = False
                for ordinal, (node, owner) in enumerate(zip(existing_notes, native_notes)):
                    proof = owner.get('source_proof')
                    if proof is None or ordinal == match['note']['ordinal']:
                        continue
                    for lyric in node.findall('lyric'):
                        payload = json.dumps([source_sha, char['source_uncompressed_row_id'], char['box'],
                                              proof['symbol_index'], lyric.get('number', '1')], sort_keys=True)
                        identifier = 'source-page-lyric-' + hashlib.sha256(payload.encode()).hexdigest()[:20]
                        if lyric.get('id') == identifier:
                            conflict = True
                            break
                    if conflict:
                        break
                if conflict:
                    rejected.append({'character': char, 'reason': 'same_source_glyph_already_bound_to_different_attack'})
                    continue
                match['note'] = {**match['note'], 'actual_head_proof': head}
            retained.append(match)
        return retained, rejected

    def eligible(token):
        if token['confidence'] >= .85:
            return True
        proof = token.get('source_uncompressed_visual_support')
        return bool(proof and proof['original_ocr_score'] == token['confidence']
                    and proof['original_text'] == token['text']
                    and proof['original_box'] == token['box']
                    and proof['uncompressed_ocr_score'] >= .9)

    # Keep all owning staff/voice/assignment/source-preservation rules exact;
    # add a single separately audited visual-support eligibility predicate.
    source = inspect.getsource(owning.attach)
    gate = "if not valid or char['confidence'] < .85:"
    assert source.count(gate) == 1
    conflict_assertion = "assert len(existing) == 1 and existing[0].get('id') == identifier and existing[0].findtext('text') == char['syllable_text']"
    assert source.count(conflict_assertion) == 1
    conflict_guard = """if not (len(existing) == 1 and existing[0].get('id') == identifier and existing[0].findtext('text') == char['syllable_text']):
                    review.append({'row_id': row['row_id'], 'text': char['text'], 'reason': 'existing_target_lyric_conflict_preserved'})"""
    namespace = {**owning.attach.__globals__, '_eligible_visual_support': eligible}
    revised = source.replace(gate, 'if not valid or not _eligible_visual_support(char):')
    revised = revised.replace(conflict_assertion, conflict_guard)
    exec(compile(revised,
                 '<source-uncompressed-visual-eligibility94>', 'exec'), namespace)
    proxy = types.SimpleNamespace(**vars(owning))
    proxy.attach = namespace['attach']
    proxy.characters = characters
    proxy.assign = assign
    proxy.write_case = write_case
    scoped = types.FunctionType(previous.attach.__code__,
        {**previous.attach.__globals__, 'owning': proxy}, previous.attach.__name__,
        previous.attach.__defaults__)
    root, audit = scoped(case, candidate, geometry, systems, rows, gray=gray)
    for addition in audit['additions']:
        match = [s for s in selected.get(addition['source_row_id'], [])
                 if s['original_box'] == addition['source_box']]
        if len(match) == 1:
            addition['uncompressed_visual_support'] = match[0]
    audit['uncompressed_support'] = [{'source_row_id': key, **p}
                                    for key, values in selected.items() for p in values]
    audit['inputs'].extend(raw_inputs)
    audit['original_ocr_scores_not_changed'] = True
    audit['no_language_prior_or_reference_used'] = True
    assert all(sha(i['path']) == i['sha256'] for i in raw_inputs)
    return root, audit
