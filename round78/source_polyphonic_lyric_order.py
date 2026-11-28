"""Use actual encoded onset order across voices, retaining assignment margins."""
import numpy as np
from scipy.optimize import linear_sum_assignment
from fractions import Fraction as F

def assign(characters, anchors, unit, events):
    if not characters:
        return [],[]
    if not anchors:
        return [],[{'character':c,'reason':'no_source_bound_sung_attack'} for c in characters]
    matrix = np.full((len(characters),len(anchors)+len(characters)),1e6)
    for i,c in enumerate(characters):
        matrix[i,len(anchors)+i] = 4.0
        for j,n in enumerate(anchors):
            distance = abs(c['x']-n['x'])/unit
            if distance<=1.6:
                matrix[i,j] = distance*distance
    rr,cc = linear_sum_assignment(matrix)
    total = float(matrix[rr,cc].sum())
    accepted,rejected = [],[]
    for i,j in zip(rr,cc):
        if j>=len(anchors):
            rejected.append({'character':characters[i],'reason':'no_unique_nearby_note'})
            continue
        cost = matrix[i,j]
        matrix[i,j] = 1e6
        ar,ac = linear_sum_assignment(matrix)
        margin = float(matrix[ar,ac].sum()-total)
        matrix[i,j] = cost
        if margin<.25:
            rejected.append({'character':characters[i],'reason':'ambiguous_syllable_to_attack','margin':margin})
        else:
            accepted.append({'character':characters[i],'note':anchors[j],'distance_spaces':float(cost**.5),'assignment_margin':margin})
    accepted.sort(key=lambda r:r['character']['x'])
    conflicts = set()
    for a,b in zip(accepted,accepted[1:]):
        ea,eb=events[a['note']['ordinal']],events[b['note']['ordinal']]
        if ea['part']!=eb['part']or ea['staff']!=eb['staff']or (ea['measure_index'],F(ea['onset']))>=(eb['measure_index'],F(eb['onset'])):
            conflicts.update([a['note']['ordinal'],b['note']['ordinal']])
    if conflicts:
        rejected.extend({'character':r['character'],'reason':'source_reading_order_conflict'}for r in accepted if r['note']['ordinal'] in conflicts)
        accepted = [r for r in accepted if r['note']['ordinal'] not in conflicts]
    return accepted,rejected

