"""Propose missed rails from independently proved filled-cluster stem ends.

Actual thick rails and complete terminal stems are required; no count, pitch,
decoder rhythm, or reference score is used to propose a beam.
"""
import copy
import itertools

import cv2
import numpy as np

from beam_graph import physical_line
from source_consensus_staff_shapes import read as shapes
from source_extended_stem import stem
from octave_lines import staff_lines


def recover(gray, raw, seg):
    out = copy.deepcopy(raw)
    u = raw['unit']
    ink = (gray < 110).astype('uint8') * 255
    groups = seg.get('filled_chord_cluster_recovery', {}).get('accepted', [])
    proposals = []
    for a, b in itertools.combinations(groups, 2):
        if a['staff_index'] != b['staff_index']:
            continue
        sa, sb = a['proof']['actual_common_stem'], b['proof']['actual_common_stem']
        if sa['direction'] != sb['direction']:
            continue
        if sa['x'] > sb['x']:
            sa, sb = sb, sa
        dx = sb['x'] - sa['x']
        if not 1.5*u < dx < 12*u or abs(sb['free_y']-sa['free_y']) > .5*dx:
            continue
        rail = physical_line(ink, [sa['x'], sa['free_y']+.15*u*(1 if sa['direction']=='up' else -1), sb['x'], sb['free_y']+.15*u*(1 if sb['direction']=='up' else -1)], u)
        if rail is None or rail['x_end']-rail['x_start'] < 2.5*u:
            continue
        if any(abs(q['slope']-rail['slope']) < .04 and abs(q['slope']*sa['x']+q['intercept']-(rail['slope']*sa['x']+rail['intercept'])) < .22*u and min(q['x_end'],rail['x_end'])>max(q['x_start'],rail['x_start']) for q in out['beams']):
            continue
        members = []
        for hi, head in enumerate(seg['heads']):
            hx, hy = head['center']
            if not rail['x_start']-1.5*u < hx < rail['x_end']+1.5*u:
                continue
            if not 1.2*u < abs(rail['slope']*hx+rail['intercept']-hy) < 32*u:
                continue
            si = min(range(len(seg['staffs'])), key=lambda j:abs(np.mean(staff_lines(seg['staffs'][j],hx))-hy))
            if si != a['staff_index']:
                continue
            positive = head.get('filled_cluster_proof', {}).get('shape')
            if positive is None:
                matches = [s for s in shapes(gray,head,seg['staffs'][si],u) if s['accepted'] and s['kind']=='filled' and np.hypot(*(np.array(s['center'])-head['center'])) < .35*u]
                if len(matches) != 1:
                    continue
                positive = matches[0]
            contact = stem(gray, {'center':positive['center'],'size':positive['size']}, u, sa['direction']=='up')
            if contact is None:
                continue
            if not rail['x_start']-.35*u < contact['x'] < rail['x_end']+.35*u:
                continue
            by = rail['slope']*contact['x']+rail['intercept']
            if abs(contact['free_y']-by) > .55*u:
                continue
            members.append({'head_id':hi,'head_center':head['center'],'stem_x':contact['x'],'beam_y':by,'stem_direction':sa['direction'],'stem_support':contact['actual_path_support'],'actual_terminated_stem':contact})
        attacks=[]
        for h in sorted(members,key=lambda h:h['stem_x']):
            if not attacks or h['stem_x']-np.mean([v['stem_x']for v in attacks[-1]]) > .5*u:
                attacks.append([])
            attacks[-1].append(h)
        if len(attacks)<3:
            continue
        added={**rail,'id':len(out['beams']),'attacks':[{'stem_x':float(np.mean([h['stem_x']for h in hh])),'heads':hh,'head_ids':[h['head_id']for h in hh]}for hh in attacks],'attack_count':len(attacks),'heads':len(members),'source':'positive_cluster_terminal_stem_endpoints','reference_used':False}
        out['beams'].append(added)
        proposals.append({'id':added['id'],'cluster_ids':[a['original_head_id'],b['original_head_id']],'actual_source_endpoints':[sa,sb],'span':[rail['x_start'],rail['x_end']],'attacks':len(attacks)})
    out['positive_cluster_rail_recovery'] = proposals
    return out
