"""Revise only source-supported non-adjacent melodic ties in a new reading."""
import copy
from collections import defaultdict
from fractions import Fraction
import math
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round103'))
from missing_heads import center, ink_support, FILLED


def curve_pixels(gray, box, sp):
    x0, y0, x1, y1 = box
    columns = []
    for x in range(max(0, math.ceil(x0)), min(len(gray[0]), math.floor(x1)+1)):
        rows = [y for y in range(max(0, math.ceil(y0)), min(len(gray), math.floor(y1)+1))
                if int(gray[y][x]) < 160]
        if rows:
            columns.append((x, median(rows)))
    if len(columns) < .85 * (x1-x0):
        return None
    width = x1-x0
    left = [y for x, y in columns if x < x0 + .15*width]
    right = [y for x, y in columns if x > x1 - .15*width]
    middle = [y for x, y in columns if abs(x-(x0+x1)/2) < .15*width]
    if not left or not right or not middle:
        return None
    a, b, c = median(left), median(middle), median(right)
    if (b-a)*(b-c) <= 0 or min(abs(b-a), abs(b-c)) < .25*sp:
        return None
    return dict(ink_column_fraction=len(columns)/width, end_y=[a, c], middle_y=b)


def supported(symbol, token, event, staff, heads, gray):
    if symbol['cls'] not in FILLED or token.get('cls', {}).get('v') != symbol['cls']:
        return False
    if event['chord'] or event['grace'] != 'none' or token.get('chord', 1) > .05:
        return False
    thresholds = {'real': .99, 'cls': .95, 'voice': .95, 'pos': .95, 'alter': .95}
    if any(token.get(k, {}).get('p', 0) < p for k, p in thresholds.items()):
        return False
    if token.get('grace', {}).get('v') != 'none' or token.get('onset_p', 0) < .95:
        return False
    if token['voice']['v'] != event['voice'] or event['onset'] is None or event['onset_p'] < .95:
        return False
    sp = staff['sp']; x, y = center(symbol)
    a, b, c, d = symbol['box']
    if not (.8 <= (c-a)/sp <= 2.4 and .6 <= (d-b)/sp <= 1.5):
        return False
    if abs(((staff['y0']+staff['y1'])/2-y)*2/sp - token['pos']['v']) > .6:
        return False
    matches = [h for h in heads if math.dist(h['center'], (x, y)) < .25*sp]
    return len(matches) == 1 and ink_support(gray, symbol['box']) >= .8


def temporal_chain(events):
    times = [Fraction(round(e['onset']*48), 48) for e in events]
    return all(a < b and abs(a+Fraction(e['dur'])-b) <= Fraction(1, 48)
               for a, b, e in zip(times, times[1:], events))


def pair_proposal(pair, layout, tokens, events_by_id, heads, gray):
    if pair['next'] or pair['stop'] is None:
        return None
    start, stop = pair['start']['si'], pair['stop']['si']; syms = layout['syms']
    a, z = syms[start], syms[stop]
    if (a['staff'], a['bar']) != (z['staff'], z['bar']) or a['staff'] < 0:
        return None
    if len(events_by_id[start]) != 1 or len(events_by_id[stop]) != 1:
        return None
    ae, ze = events_by_id[start][0], events_by_id[stop][0]
    pitch = lambda e: (e['step'], e['octave'], e['alter'])
    if pitch(pair['start']) != pitch(pair['stop']):
        return None
    if pitch(ae) != pitch(ze) or ae['voice'] != ze['voice'] or tokens[str(start)].get('tie', 0) <= .5:
        return None
    ax, _ = center(a); zx, _ = center(z)
    interior = [s for s in syms if s['staff'] == a['staff'] and s['bar'] == a['bar']
                and s['cls'].startswith(('note_', 'rest_', 'mRest_')) and ax < center(s)[0] < zx]
    if not interior:
        return None
    group = [a, *sorted(interior, key=lambda s: center(s)[0]), z]
    if any(len(events_by_id[s['i']]) != 1 for s in group):
        return None
    decoded = [events_by_id[s['i']][0] for s in group]; staff = layout['staves'][a['staff']]
    attack_times = {e['onset'] for e in decoded}
    for si, event_list in events_by_id.items():
        symbol = syms[si]
        if (symbol['staff'], symbol['bar']) != (a['staff'], a['bar']):
            continue
        if any(e['chord'] and e['onset'] in attack_times for e in event_list):
            return None
    if any(e['voice'] != ae['voice'] for e in decoded):
        return None
    if any(not supported(s, tokens[str(s['i'])], e, staff, heads, gray) for s, e in zip(group, decoded)):
        return None
    if not all(pitch(e) != pitch(ae) for e in decoded[1:-1]) or not temporal_chain(decoded):
        return None
    sp = staff['sp']; curves = []
    for c in syms:
        token = tokens.get(str(c['i']), {})
        if c['staff'] != a['staff'] or c['cls'] != 'curve' or token.get('cls', {}).get('v') != 'curve':
            continue
        if token.get('real', {}).get('p', 0) < .9 or token['cls'].get('p', 0) < .99:
            continue
        if abs(c['box'][0]-ax) > 1.5*sp or abs(c['box'][2]-zx) > 1.5*sp:
            continue
        proof = curve_pixels(gray, c['box'], sp)
        if proof:
            curves.append((c['i'], proof))
    if len(curves) != 1:
        return None
    return dict(start=start, stop=stop, interior=[s['i'] for s in group[1:-1]],
                curve=curves[0][0], curve_pixels=curves[0][1], source_staff=a['staff'],
                source_bar=a['bar'], voice=ae['voice'], decoded_timing_contiguous=True)


def classify(layout, tokens, pairs, events, heads, gray):
    events_by_id = defaultdict(list)
    for event in events:
        events_by_id[event['si']].append(event)
    proposed = [pair_proposal(p, layout, tokens, events_by_id, heads, gray) for p in pairs]
    return [p for p in proposed if p is not None]


def revise_tokens(tokens, proposals):
    revised = copy.deepcopy(tokens); audit = []
    for p in proposals:
        key = str(p['start']); old = revised[key]['tie']
        revised[key]['tie'] = 0.0
        audit.append(dict(**p, old_tie=old, new_tie=0.0))
    return revised, audit
