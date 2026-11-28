"""Reduce explicitly serialized, source-coincident chord heads to one lyric slot."""
import copy
import xml.etree.ElementTree as ET
from pathlib import Path
import copisteria_lyrics as owning
from xml_events import analyze

def coalesce(anchors,notes,events,unit):
    by_id={a['ordinal']:a for a in anchors}
    groups={};last=None
    for i,note in enumerate(notes):
        if note.find('chord')is None:
            last=i;groups[i]=[i]
        elif last is not None:
            groups[last].append(i)
    remove=set();roots={}
    fields=['part','measure_index','onset','duration','voice','staff','grace','rest']
    for root,members in groups.items():
        if len(members)<2 or not all(i in by_id for i in members):continue
        if any(events[i]['rest']or events[i]['grace']for i in members):continue
        if not all(all(events[i][k]==events[root][k]for k in fields)for i in members):continue
        aa=[by_id[i]for i in members]
        if len({a['source_staff']for a in aa})!=1:continue
        if max(a['x']for a in aa)-min(a['x']for a in aa)>.45*unit:continue
        roots[root]={**by_id[root],'source_chord_attack':{
            'root_note_ordinal':root,'all_member_ordinals':members,
            'source_symbols':[a['source_symbol']for a in aa],
            'same_exported_clock_voice_staff_and_duration':True,
            'source_head_x_span_spaces':(max(a['x']for a in aa)-min(a['x']for a in aa))/unit,
            'individual_part_roles_and_total_score_accuracy_verified':False}}
        remove.update(members[1:])
    return [roots.get(a['ordinal'],a)for a in anchors if a['ordinal']not in remove]

def plan(case,candidate,rows_path):
    notes=list(ET.parse(candidate).getroot().iter('note'))
    events=analyze(Path(candidate))[1]
    original=owning.assign_characters
    def assign(chars,anchors,unit):
        return original(chars,coalesce(anchors,notes,events,unit),unit)
    owning.assign_characters=assign
    try:
        result=owning.plan(case,candidate,rows_path)
        result['source_coincident_serialized_chords_share_one_lyric_slot']=True
        return result
    finally:
        owning.assign_characters=original

def guard_controls():
    a=[{'ordinal':0,'x':100.,'source_staff':1,'source_symbol':11},
       {'ordinal':1,'x':100.2,'source_staff':1,'source_symbol':12}]
    n=[ET.fromstring('<note><pitch/></note>'),ET.fromstring('<note><chord/><pitch/></note>')]
    e=[{'part':1,'measure_index':1,'onset':'0','duration':'1','voice':'1','staff':'1','grace':False,'rest':False}for _ in n]
    positive=coalesce(a,n,e,20)
    checks=[{'name':'complete-coincident-chord-has-one-slot-with-both-source-identities',
        'passed':len(positive)==1 and positive[0]['source_chord_attack']['source_symbols']==[11,12]}]
    for field,value in [('voice','2'),('onset','1')]:
        changed=copy.deepcopy(e);changed[1][field]=value
        checks.append({'name':f'different-{field}-cannot-be-coalesced','passed':len(coalesce(a,n,changed,20))==2})
    shifted=copy.deepcopy(a);shifted[1]['x']=140
    checks.append({'name':'separated-original-heads-cannot-be-coalesced','passed':len(coalesce(shifted,n,e,20))==2})
    changed=copy.deepcopy(n);changed[1].remove(changed[1].find('chord'))
    checks.append({'name':'two-explicit-independent-attacks-stay-independent','passed':len(coalesce(a,changed,e,20))==2})
    return checks
