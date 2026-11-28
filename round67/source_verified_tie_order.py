"""Order existing continuation ties after verifying their existing neighbors.

Does not infer, add, delete or extend a tie. Reorders only existing stop/start
tags on a note whose incoming and outgoing same-voice equal-pitch links exist.
"""
import copy
import hashlib
import json
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sequence(root):
    notes=[];measures={}
    for pi,part in enumerate(root.findall('part'),1):
        division=1;meter=None;offset=F(0)
        for mi,m in enumerate(part.findall('measure'),1):
            cursor=F(0);last=F(0);end=F(0);local=[];valid=True
            for c in m:
                if c.tag=='attributes':
                    if c.findtext('divisions'):division=int(c.findtext('divisions'))
                    if division<=0:raise ValueError('nonpositive_divisions')
                    for t in c.findall('time'):
                        if t.find('senza-misura')is not None or not t.findtext('beats','').isdigit()or not t.findtext('beat-type','').isdigit():meter=None
                        else:meter=F(int(t.findtext('beats'))*4,int(t.findtext('beat-type')))
                        if cursor:valid=False
                elif c.tag in ['backup','forward']:
                    cursor+=F(int(c.findtext('duration','0')),division)*(-1 if c.tag=='backup'else 1)
                    if cursor<0:valid=False
                elif c.tag=='note':
                    chord=c.find('chord')is not None;grace=c.find('grace')is not None;onset=last if chord else cursor
                    if not chord:last=onset
                    duration=F(0)if grace else F(int(c.findtext('duration','0')),division)
                    if not chord and not grace:cursor+=duration
                    end=max(end,onset+duration)
                    pitch=c.find('pitch');value=None if pitch is None else[pitch.findtext('step'),int(pitch.findtext('alter','0')),int(pitch.findtext('octave'))]
                    q={'part':pi,'measure':mi,'staff':c.findtext('staff','1'),'voice':c.findtext('voice','1'),'onset':str(onset),'duration':str(duration),'absolute_onset':str(offset+onset),'pitch':value,'grace':grace,'node':c}
                    if value is not None:q['ordinal']=len(notes);notes.append(q)
                    local.append(q)
            length=end if m.get('implicit')=='yes'else meter
            if length is None or length<=0 or end>length:valid=False
            blocked=bool(m.findall('barline/repeat')or m.findall('barline/ending')or any(c.tag in ['segno','coda']for c in m.iter())or any(k in ['dacapo','dalsegno','tocoda','fine']for s in m.findall('.//sound')for k in s.attrib))
            measures[pi,mi]={'node':m,'length':str(length)if length is not None else None,'valid':valid,'repeat_jump_or_ending':blocked,'events':local}
            if length is None:offset=end+offset
            else:offset+=length
    return notes,measures


def tie_set(node):
    ties=node.findall('tie');containers=[n for n in node.findall('notations')if n.findall('tied')]
    if len(containers)!=1:return None
    tied=containers[0].findall('tied')
    if any(set(c.attrib)!={'type'}for c in ties):return None
    if any(c.get('type')not in ['start','stop']for c in ties+tied):return None
    if any(len([c for c in group if c.get('type')==kind])>1 for group in [ties,tied]for kind in ['start','stop']):return None
    if sorted(c.get('type')for c in ties)!=sorted(c.get('type')for c in tied):return None
    return ties,containers[0],tied


def identity(n):return {k:v for k,v in n.items()if k!='node'}


def plan(candidate):
    candidate=Path(candidate).resolve();root=ET.parse(candidate).getroot();proposals=[];review=[]
    try:notes,measures=sequence(root)
    except (ValueError,ZeroDivisionError,TypeError):return {'candidate':str(candidate),'candidate_sha256':sha(candidate),'proposals':[],'review':[{'reason':'exact_existing_event_clock_required'}],'reference_used':False}
    for n in notes:
        current=tie_set(n['node'])
        if current is None:continue
        sounding,notation,visible=current
        if sorted(c.get('type')for c in sounding)!=['start','stop']:continue
        wrong=[tag for tag,group in [('tie',sounding),('tied',visible)]if [c.get('type')for c in group]==['start','stop']]
        if not wrong:continue
        key=[n[k]for k in ['part','staff','voice','pitch']];onset=F(n['absolute_onset']);end=onset+F(n['duration'])
        eligible=[q for q in notes if q['ordinal']!=n['ordinal']and[q[k]for k in ['part','staff','voice','pitch']]==key and not q['grace']and F(q['duration'])>0]
        previous=[q for q in eligible if F(q['absolute_onset'])+F(q['duration'])==onset];following=[q for q in eligible if F(q['absolute_onset'])==end]
        if n['grace']or F(n['duration'])<=0 or len(previous)!=1 or len(following)!=1:
            review.append({'ordinal':n['ordinal'],'reason':'unique_existing_incoming_and_outgoing_events_required'});continue
        left,right=previous[0],following[0];ll,rr=tie_set(left['node']),tie_set(right['node'])
        if ll is None or rr is None or not any(c.get('type')=='start'for c in ll[0])or not any(c.get('type')=='stop'for c in rr[0]):continue
        chain=range(left['measure'],right['measure']+1)
        if not chain or any((n['part'],mi)not in measures or not measures[n['part'],mi]['valid']or measures[n['part'],mi]['repeat_jump_or_ending']for mi in chain):
            review.append({'ordinal':n['ordinal'],'reason':'unambiguous_linear_existing_traversal_required'});continue
        endpoints=[next(c for c in ll[2]if c.get('type')=='start'),*visible,next(c for c in rr[2]if c.get('type')=='stop')]
        if len({c.get('number','1')for c in endpoints})!=1:continue
        interval_events=[q for mi in chain for q in measures[n['part'],mi]['events']if[q[k]for k in ['staff','voice']]==[n['staff'],n['voice']]]
        if any(q['pitch']is None and F(q['absolute_onset'])<end and F(q['absolute_onset'])+F(q['duration'])>onset for q in interval_events):continue
        if any(q['ordinal']!=n['ordinal']and q['pitch']==n['pitch']and q['absolute_onset']==n['absolute_onset']for q in notes if q['part']==n['part']and q['staff']==n['staff']and q['voice']==n['voice']):continue
        proposals.append({'ordinal':n['ordinal'],'note':identity(n),'previous':identity(left),'following':identity(right),'reorder_existing_tags':wrong,'existing_sounding_and_visible_links_on_all_endpoints':True,'exact_equal_written_pitch_same_staff_voice':True,'existing_actual_durations_unmodified':True,'no_repeat_jump_or_ending_ambiguity':True,'no_tie_added_removed_or_inferred':True})
    return {'candidate':str(candidate),'candidate_sha256':sha(candidate),'proposals':proposals,'review':review,'reference_used':False}


def apply(proof,candidate,target):
    candidate,target=Path(candidate),Path(target);assert candidate.resolve()!=target.resolve()
    before=candidate.read_bytes()
    if sha(candidate)!=proof['candidate_sha256']:
        target.write_bytes(before);return {'changes':[],'withheld':[{'reason':'candidate_changed_or_already_applied'}]}
    if plan(candidate)!=proof:
        target.write_bytes(before);return {'changes':[],'withheld':[{'reason':'existing_notation_replay_differs'}]}
    if not proof['proposals']:
        target.write_bytes(before);return {'changes':[],'withheld':[],'reference_used':False}
    root=ET.fromstring(before);notes,_=sequence(root);saved=[];changes=[]
    for p in proof['proposals']:
        n=notes[p['ordinal']];assert identity(n)==p['note'];ties,notation,tied=tie_set(n['node'])
        for tag in p['reorder_existing_tags']:
            parent,cc=(n['node'],ties)if tag=='tie'else(notation,tied);indices=[list(parent).index(c)for c in cc];assert [c.get('type')for c in cc]==['start','stop'];children=list(parent);children[indices[0]],children[indices[1]]=children[indices[1]],children[indices[0]];parent[:]=children;saved.append((parent,indices))
        changes.append({'ordinal':p['ordinal'],'measure':n['measure'],'reordered_existing_tags':p['reorder_existing_tags']})
    pending=target.with_suffix('.pending.musicxml');ET.ElementTree(root).write(pending,encoding='utf-8',xml_declaration=True);serialized=ET.parse(pending).getroot();after,_=sequence(serialized)
    assert [identity(n)for n in after]==[identity(n)for n in notes]
    for parent,indices in reversed(saved):
        children=list(parent);children[indices[0]],children[indices[1]]=children[indices[1]],children[indices[0]];parent[:]=children
    assert ET.tostring(root)==ET.tostring(ET.fromstring(before)),'Unrelated XML content changed'
    assert not plan(pending)['proposals'],'Reordering should be idempotent'
    pending.replace(target)
    return {'changes':changes,'withheld':[],'reference_used':False,'all_existing_event_clocks_pitches_and_expression_content_preserved':True,'only_existing_continuation_stop_start_order_changed':True,'no_tie_or_duration_added_removed_or_inferred':True,'candidate_sha256':sha(target)}
