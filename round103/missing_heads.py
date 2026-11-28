"""Source-supported append of missing heads; native symbols and tokens stay intact."""
import copy
import hashlib
import math
from collections import Counter
from pathlib import Path


def verify_sources(native_image, alternate_image, geometry_audit):
    digest = hashlib.sha256(Path(native_image).read_bytes()).hexdigest()
    if hashlib.sha256(Path(alternate_image).read_bytes()).hexdigest() != digest:
        raise ValueError('Alternate reading is from different source pixels')
    if geometry_audit.get('image_sha256') != digest:
        raise ValueError('Independent geometry is from different source pixels')
    return digest


def center(symbol):
    a, b, c, d = symbol['box']
    return (a + c) / 2, (b + d) / 2


def ink_support(gray, box):
    a, b, c, d = box
    x, y = (a + c) / 2, (b + d) / 2
    w, h = c - a, d - b
    samples = [int(gray[j][i]) < 160
               for j in range(max(0, math.ceil(b)), min(len(gray), math.floor(d) + 1))
               for i in range(max(0, math.ceil(a)), min(len(gray[0]), math.floor(c) + 1))
               if ((i - x) / (.36 * w)) ** 2 + ((j - y) / (.36 * h)) ** 2 <= 1]
    return sum(samples) / len(samples) if samples else 0.0


def staff_match(staff, alternate):
    sp = staff['sp']
    return (sp > 0 and .9 <= alternate['sp'] / sp <= 1.1
            and abs(staff['y0'] - alternate['y0']) <= .25 * sp
            and abs(staff['y1'] - alternate['y1']) <= .25 * sp)


FILLED = {'note_quarter', 'note_eighth', 'note_16th', 'note_32nd', 'note_64th',
          'note_128th', 'note_256th'}


def proposals(native, alternate, alternate_tokens, heads, gray):
    result = []
    native_notes = [s for s in native['syms'] if s['cls'].startswith(('note_', 'rest_', 'mRest_'))]
    for symbol in alternate['syms']:
        token = alternate_tokens.get(str(symbol['i']), {})
        if symbol['cls'] not in FILLED or token.get('cls', {}).get('v') != symbol['cls']:
            continue
        if token.get('grace', {}).get('v') != 'none' or token.get('chord', 1) > .05:
            continue
        thresholds = {'real': .99, 'cls': .99, 'pos': .95, 'voice': .95, 'alter': .95}
        if any(token.get(k, {}).get('p', 0) < threshold for k, threshold in thresholds.items()):
            continue
        si = symbol.get('staff', -1)
        if not 0 <= si < len(alternate['staves']):
            continue
        matches = [i for i, staff in enumerate(native['staves'])
                   if staff_match(staff, alternate['staves'][si])]
        if len(matches) != 1:
            continue
        staff_index = matches[0]; staff = native['staves'][staff_index]; sp = staff['sp']
        x, y = center(symbol)
        source_position = ((staff['y0'] + staff['y1']) / 2 - y) * 2 / sp
        if abs(source_position - token['pos']['v']) > .6:
            continue
        bars = [i for i, measure in enumerate(staff['bars'])
                if native['syms'][measure]['box'][0] < x < native['syms'][measure]['box'][2]]
        if len(bars) != 1:
            continue
        if any(math.dist(center(n), (x, y)) < .75 * sp for n in native_notes):
            continue
        support = [i for i, head in enumerate(heads) if math.dist(head['center'], (x, y)) < .25 * sp]
        if len(support) != 1:
            continue
        a, b, c, d = symbol['box']
        if not (.8 <= (c - a) / sp <= 2.4 and .6 <= (d - b) / sp <= 1.5):
            continue
        ink = ink_support(gray, symbol['box'])
        if ink < .8:
            continue
        result.append(dict(alternate_id=symbol['i'], native_staff=staff_index, native_bar=bars[0],
                           geometry_head=support[0], inner_ink_fraction=ink,
                           source_position=source_position, box=list(symbol['box'])))
    counts = Counter(p['geometry_head'] for p in result)
    return [p for p in result if counts[p['geometry_head']] == 1]


def recover(native, native_tokens, alternate, alternate_tokens, heads, gray):
    if any(native[k] != alternate[k] for k in ['width', 'height']):
        raise ValueError('Reading image dimensions differ')
    if len(gray) != native['height'] or len(gray[0]) != native['width']:
        raise ValueError('Source pixel dimensions differ')
    if [s['i'] for s in native['syms']] != list(range(len(native['syms']))):
        raise ValueError('Native source identities are not contiguous')
    layout = copy.deepcopy(native); tokens = copy.deepcopy(native_tokens)
    added = proposals(native, alternate, alternate_tokens, heads, gray)
    symbols = {s['i']: s for s in alternate['syms']}
    for proof in added:
        old_id = proof['alternate_id']; symbol = copy.deepcopy(symbols[old_id])
        symbol.update(i=len(layout['syms']), staff=proof['native_staff'], bar=proof['native_bar'])
        layout['syms'].append(symbol); tokens[str(symbol['i'])] = copy.deepcopy(alternate_tokens[str(old_id)])
        proof['native_id'] = symbol['i']
    return layout, tokens, dict(added=added, native_symbols_preserved=True, native_tokens_preserved=True,
                               native_staff_grid_preserved=True, whole_score_accuracy_verified=False)
