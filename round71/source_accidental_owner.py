"""Veto a legacy accidental edit contradicted by source clef and pitch ruler.

This is an additional contradiction check, not proof that every legacy edit
has an independently confirmed owner. Unresolved source context is reported
and retains the legacy decision. No new alteration is proposed by this layer.
"""
import copy
import xml.etree.ElementTree as ET

from octave_lines import staff_lines
from source_consensus_ruler_pitch import read as source_pitch
from source_small_clef_context import build as clefs, at as clef_at


def filter_plan(gray, segmentation, voices, original):
    result = copy.deepcopy(original)
    origins = {c.get('source_explicit_note_ordinal', c['note_ordinal'])
               for c in original['changes']}
    evidence = [e for e in original['source_glyph_evidence'] if e['note_ordinal'] in origins]
    audit = {'proofs':[], 'vetoed_note_ordinals':[], 'new_alterations_proposed':False,
             'unresolved_context_retains_legacy_decision':True, 'reference_used':False}
    if not evidence:
        result['source_accidental_owner_audit'] = audit
        return result, audit
    root = ET.parse(original['primary']).getroot()
    parts = root.findall('part')
    if len(parts) != 1:
        audit['unresolved_reason'] = 'single_piano_part_required'
        result['source_accidental_owner_audit'] = audit
        return result, audit
    per_system = int(parts[0].findtext('measure/attributes/staves', '1'))
    context = clefs(gray, segmentation, voices)
    for e in evidence:
        x, y = e['head_center']
        candidates = list(range(int(e['staff'])-1, len(segmentation['staffs']), per_system))
        row = {'note_ordinal':e['note_ordinal'], 'status':'unresolved'}
        if candidates:
            si = min(candidates, key=lambda i:abs(sum(staff_lines(segmentation['staffs'][i], x))/5-y))
            staff = segmentation['staffs'][si]
            clef = clef_at(context, si, x)
            if clef is not None:
                head = {'center':[x, e['glyph']['pitch_y']],
                        'size':segmentation['heads'][e['head_id']]['size']}
                pitch = source_pitch(gray, head, staff, clef[0], e['unit'])
                if pitch is not None:
                    target = e['octave']*7 + 'CDEFGAB'.index(e['step'])
                    row.update(status='consistent' if pitch['index']==target else 'contradiction',
                               source_glyph_pitch_index=pitch['index'], target_pitch_index=target,
                               staff_index=si, source_clef=clef, source_ruler=pitch)
        audit['proofs'].append(row)
        if row['status'] == 'contradiction':
            audit['vetoed_note_ordinals'].append(e['note_ordinal'])
    veto = set(audit['vetoed_note_ordinals'])
    result['changes'] = [c for c in original['changes']
                         if c['note_ordinal'] not in veto
                         and c.get('source_explicit_note_ordinal') not in veto]
    result['source_accidental_owner_audit'] = audit
    return result, audit
