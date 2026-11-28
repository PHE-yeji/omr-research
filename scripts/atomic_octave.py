"""Conservative publication gate for a provisional octave repair.

Candidate files remain review material. If any note in a span is unresolved,
or if note alignment was rejected, publish none of that span's changes. Linked
continuation spans form a single transaction. This is not an accuracy proof.
"""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'optimal-omr/scripts'))
from normalize_musicxml import normalize
from score_mapping import read_notes

def publish(primary,candidate,audit,output):
    original=ET.parse(primary).getroot();notes=read_notes(original)
    spans=audit['spans'];groups=[{i} for i in range(len(spans))]
    for i,s in enumerate(spans):
        dest=s.get('continuation_to_staff')
        if dest is None:continue
        targets=[j for j,n in enumerate(spans) if n['staff_index']==dest and n['direction']==s['direction'] and n['confirmed']]
        if len(targets)==1:
            selected=[g for g in groups if i in g or targets[0] in g]
            joined=set.union(*selected)
            groups=[g for g in groups if g not in selected]+[joined]
    accepted=[];transactions=[]
    success={'explicit_octave_span_and_matching_written_notehead','already_at_sounding_octave'}
    for group in groups:
        decisions=[d for d in audit['decisions'] if d['span_index'] in group]
        reasons=[]
        if not all(spans[i]['confirmed'] for i in group):reasons.append('unconfirmed_span')
        if any(d['reason'] not in success for d in decisions):reasons.append('unresolved_notes_in_span')
        if audit['alignment_rejections']:reasons.append('page_contains_rejected_note_alignment')
        if any(h['span_index'] in group for h in audit.get('unassigned_span_heads',[])):
            reasons.append('source_heads_without_recognized_note')
        heads={}
        for d in decisions:
            if d.get('head_center') is not None:
                key=tuple(d['head_center']);heads.setdefault(key,[]).append(d['xml_note_index'])
        if any(len(set(ids))>1 for ids in heads.values()):reasons.append('multiple_notes_use_same_source_head')
        changes=[d for d in decisions if d['applied']]
        if not decisions:reasons.append('no_verified_notes')
        if not reasons:
            for d in changes:
                n=notes[d['xml_note_index']]
                assert [n['step'],n['alter'],n['octave']]==d['pitch']
                n['node'].find('pitch/octave').text=str(d['new_octave'])
            accepted.extend(changes)
        transactions.append({'span_indices':sorted(group),'accepted':not reasons,'reasons':reasons,
                             'candidate_changes':len(changes),'published_changes':0 if reasons else len(changes)})
    output.parent.mkdir(parents=True,exist_ok=True)
    raw=output.with_suffix('.raw.musicxml');ET.ElementTree(original).write(raw,encoding='utf-8',xml_declaration=True)
    normalize(raw,output);raw.unlink()
    result={'candidate':str(candidate),'published':str(output),'transactions':transactions,
            'candidate_modified_notes':audit['modified_notes'],'published_modified_notes':len(accepted),
            'status':'review_required' if any(t['reasons'] for t in transactions) else 'no_unresolved_candidate_spans',
            'whole_score_accuracy_verified':False}
    output.with_suffix('.publication-audit.json').write_text(json.dumps(result,indent=2))
    return result
