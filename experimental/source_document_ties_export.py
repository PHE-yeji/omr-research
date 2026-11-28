"""Revalidate source-bound PDF tie transactions; change only two slur children."""
import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_document_ties import plan as reread,sha,FIELDS,identity
from source_temporal_notes import read
from source_counterstem_export import semantic
from xml_events import analyze

def apply(plan,candidate,target):
    candidate,target=Path(candidate),Path(target);assert candidate.resolve()!=target.resolve()
    if not plan.get('proposals'):
        target.write_bytes(candidate.read_bytes());return {'changes':[],'review':plan.get('review',[]),'reference_used':False}
    if sha(candidate)!=plan['candidate_sha256']:
        target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'candidate_changed_or_already_applied'}],'reference_used':False}
    for s in plan['source_inputs']:assert sha(s['path'])==s['sha256'],'Source input changed'
    # Re-read pixels, baseline provenance and assembled/page identities. A
    # boolean flag, edited JSON proof or stale derived geometry is no authority.
    verified=reread(plan['pages'],candidate)
    if verified!=plan:
        target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'plan_differs_from_current_complete_source_replay'}],'reference_used':False}
    root=ET.parse(candidate).getroot();before=copy.deepcopy(root);notes=read(root);oldident=[identity(n)for n in notes];used=set();changes=[]
    for p in verified['proposals']:
        start,stop=p['start_ordinal'],p['stop_ordinal'];assert start not in used and stop not in used,'Overlapping endpoint transactions';used|={start,stop}
        for ordinal,kind in [(start,'start'),(stop,'stop')]:
            node=notes[ordinal]['node'];matches=[(notation,s)for notation in node.findall('notations')for s in notation.findall('slur')if s.get('type')==kind];assert len(matches)==1;notation,slur=matches[0];notation.remove(slur);duration=node.find('duration');assert duration is not None;node.insert(list(node).index(duration)+1,ET.Element('tie',type=kind));notation.insert(0,ET.Element('tied',type=kind))
        changes.append({'pages':[p['start']['page'],p['stop']['page']],'start_ordinal':start,'stop_ordinal':stop,'pitch':[notes[start][k]for k in ['step','alter','octave']],'start_identity':identity(notes[start]),'stop_identity':identity(notes[stop]),'source_supported_temporal_adjacency':True,'source_arcs_revalidated':True})
    pending=target.with_suffix('.pending.musicxml');ET.ElementTree(root).write(pending,encoding='utf-8',xml_declaration=True);actual=ET.parse(pending).getroot();new=read(actual);assert [identity(n)for n in new]==oldident;assert analyze(candidate)[1]==analyze(pending)[1],'Note/rest event content changed'
    # Reversing precisely the authorized edit must recover every original XML
    # attribute, expression, direction, rest and musical field.
    restored=copy.deepcopy(actual);rr=read(restored);old=read(before)
    for p in verified['proposals']:
        for ordinal,kind in [(p['start_ordinal'],'start'),(p['stop_ordinal'],'stop')]:
            node=rr[ordinal]['node'];node.remove(node.find("tie[@type='%s']"%kind));notation=next(n for n in node.findall('notations')if n.find("tied[@type='%s']"%kind)is not None);notation.remove(notation.find("tied[@type='%s']"%kind));original=old[ordinal]['node'];oldnotation=next(n for n in original.findall('notations')if n.find("slur[@type='%s']"%kind)is not None);slur=oldnotation.find("slur[@type='%s']"%kind);notation.insert(list(oldnotation).index(slur),copy.deepcopy(slur))
    assert semantic(restored)==semantic(before),'Unrelated source XML content changed'
    pending.replace(target);return {'changes':changes,'reference_used':False,'all_note_rest_fields_preserved':True,'only_proved_slur_children_replaced_by_sounding_and_visible_ties':True,'all_other_xml_content_preserved':True,'source_inputs_revalidated':True,'candidate_sha256':sha(target),'general_goal_complete':False}
