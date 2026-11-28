"""Bind source-proved interval lyrics to combined native music identities."""
import copy
import hashlib
import json
import sys
import types
from pathlib import Path
from xml.etree import ElementTree as E
import cv2
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round97'))
import combined_lyrics as previous
from isolated_glyphs import load, sha, supports
from interval_positions import refine_row, propose, flat

def prepare_rows(case, rows, evidence, gray=None):
    case, rows, evidence = map(Path,[case,rows,evidence])
    data, proof = load(rows), load(evidence)
    source_sha = sha(case/'source.png')
    assert data['source']['sha256'] == proof['source_sha256'] == source_sha
    assert proof['source_rows_sha256'] == sha(rows)
    if gray is None:
        gray = cv2.imread(str(case/'source.png'),0)
    result = copy.deepcopy(data)
    additions, reviews, inputs = [], [], []
    for index,row in enumerate(data['rows']):
        candidate, audit = propose(row,gray)
        inputs.extend(audit['raw_inputs'])
        for segment in candidate['segments']:
            retained = []
            for char in segment['characters']:
                if not char.get('source_interval_position_proof'):
                    retained.append(char)
                    continue
                matches = [e for e in proof['records']if supports(e,char,row,gray)]
                if len(matches) != 1:
                    reviews.append(dict(row_id=row['row_id'],text=char['text'],reason='isolated_original_glyph_not_confirmed'))
                    continue
                char['source_isolated_glyph_evidence'] = matches[0]
                retained.append(char)
                additions.append(dict(row_id=row['row_id'],text=char['text'],box=char['box'],
                                      original_score=char['confidence']))
            segment['characters'] = retained
        result['rows'][index] = candidate
    for entry in proof['records']:
        inputs.append(dict(path=entry['image'],sha256=entry['image_sha256']))
    unique = {p['path']:p['sha256']for p in inputs}
    assert all(sha(path)==digest for path,digest in unique.items())
    result['source_interval_binding'] = dict(source_rows=str(rows.resolve()),source_rows_sha256=sha(rows),
        evidence=str(evidence.resolve()),evidence_sha256=sha(evidence),additions=additions,review=reviews,
        inputs=[dict(path=p,sha256=s)for p,s in unique.items()],
        original_characters_boxes_scores_unchanged=True,manual_reference_used=False)
    return result

def attach(case, candidate, geometry, systems, rows, gray=None):
    data = load(rows)
    binding = data['source_interval_binding']
    assert sha(binding['source_rows']) == binding['source_rows_sha256']
    assert sha(binding['evidence']) == binding['evidence_sha256']
    actual = prepare_rows(case,binding['source_rows'],binding['evidence'],gray)
    assert actual == data, 'Interval glyph evidence or prepared source rows changed'
    source = previous.scoped_previous.owning
    notes = E.parse(candidate).getroot().findall('.//note')
    source_sha = sha(Path(case)/'source.png')

    def guarded_assign(tokens, anchors, unit, events):
        accepted, rejected = source.assign(tokens,anchors,unit,events)
        retained = []
        for match in accepted:
            char, anchor = match['character'],match['note']
            conflict = False
            for ordinal,node in enumerate(notes):
                if ordinal == anchor['ordinal']:
                    continue
                for lyric in node.findall('lyric'):
                    payload = json.dumps([source_sha,char['combined_source_row_id'],char['box'],
                                          anchor['source_symbol'],lyric.get('number','1')],sort_keys=True)
                    identifier = 'source-page-lyric-'+hashlib.sha256(payload.encode()).hexdigest()[:20]
                    if lyric.get('id') == identifier:
                        conflict = True
            if conflict:
                rejected.append(dict(character=char,reason='source_glyph_id_present_on_different_attack'))
            else:
                retained.append(match)
        return retained,rejected

    source_proxy = types.SimpleNamespace(**vars(source))
    source_proxy.assign = guarded_assign
    scope_proxy = types.SimpleNamespace(**vars(previous.scoped_previous))
    scope_proxy.owning = source_proxy
    adapted = types.FunctionType(previous.attach.__code__,
        {**previous.attach.__globals__,'refine_row':refine_row,'scoped_previous':scope_proxy},
        previous.attach.__name__,previous.attach.__defaults__)
    root, audit = adapted(case,candidate,geometry,systems,rows,gray=gray)
    audit['inputs'].extend([dict(path=binding['source_rows'],sha256=binding['source_rows_sha256']),
                           dict(path=binding['evidence'],sha256=binding['evidence_sha256']),*binding['inputs']])
    assert all(sha(p['path'])==p['sha256']for p in audit['inputs'])
    audit['source_interval_binding'] = binding
    return root, audit
