"""Replace only an exact, source-proved empty forward by a missing body attack."""
import collections,copy,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_missing_body import plan as reread,sha,identity
from source_temporal_notes import read
from source_counterstem_export import semantic
from xml_events import analyze

def apply(plan,candidate,target):
    candidate,target=Path(candidate),Path(target);assert candidate.resolve()!=target.resolve()
    if not plan.get('proposals'):target.write_bytes(candidate.read_bytes());return {'changes':[],'review':plan.get('review',[]),'reference_used':False}
    if sha(candidate)!=plan['candidate_sha256']:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'candidate_changed_or_already_applied'}],'reference_used':False}
    for s in plan['source_inputs']:assert sha(s['path'])==s['sha256'],'Source input changed'
    inputs=plan['inference_inputs'];verified=reread(**{k:Path(v)for k,v in inputs.items()},candidate=candidate)
    # Caller argument paths are retained so proof replay never guesses a
    # segmentation/model identity from a directory name.
    verified['inference_inputs']=inputs
    if verified!=plan:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'plan_differs_from_current_source_replay'}],'reference_used':False}
    root=ET.parse(candidate).getroot();before=copy.deepcopy(root);division=1;gaps=[]
    for mi,m in enumerate(root.findall('part/measure'),1):
        cursor=F(0)
        for ci,c in enumerate(m):
            if c.tag=='attributes'and c.findtext('divisions'):division=int(c.findtext('divisions'))
            elif c.tag in ['forward','backup']:
                duration=F(int(c.findtext('duration','0')),division)
                if c.tag=='forward':gaps.append({'measure':mi,'child_index':ci,'node':c,'onset':str(cursor),'duration':str(duration),'voice':c.findtext('voice'),'staff':c.findtext('staff'),'division':division})
                cursor+=duration*(-1 if c.tag=='backup'else 1)
            elif c.tag=='note'and c.find('chord')is None and c.find('grace')is None:cursor+=F(int(c.findtext('duration','0')),division)
    tasks=[];used=set()
    for p in plan['proposals']:
        for r in p['source_rows']:
            if r['id']not in p['missing_ids']:continue
            matching=[g for g in gaps if(g['measure'],g['onset'],g['duration'],g['voice'],g['staff'])==(p['measure'],r['onset'],r['duration'],r['voice'],r['staff'])]
            if len(matching)!=1 or id(matching[0]['node'])in used:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'exact_existing_forward_gap_not_unique'}],'reference_used':False}
            gap=matching[0]
            if gap['node'].attrib or any(c.tag not in ['duration','voice','staff']for c in gap['node']):target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'gap_has_protected_content'}],'reference_used':False}
            used.add(id(gap['node']));tasks.append((p,r,gap))
    changes=[]
    for p,r,gap in tasks:
        n=ET.Element('note');pitch=ET.SubElement(n,'pitch');ET.SubElement(pitch,'step').text=r['step']
        if r['alter']:ET.SubElement(pitch,'alter').text=str(r['alter'])
        ET.SubElement(pitch,'octave').text=str(r['octave']);duration=F(r['duration'])*gap['division'];assert duration.denominator==1;ET.SubElement(n,'duration').text=str(int(duration));ET.SubElement(n,'voice').text=r['voice'];ET.SubElement(n,'type').text=r['value']['type'];ET.SubElement(n,'stem').text=r['value']['stem']['direction'];ET.SubElement(n,'staff').text=r['staff'];m=root.findall('part/measure')[p['measure']-1];m[gap['child_index']]=n;changes.append({'measure':p['measure'],'source_head_id':r['id'],'staff':r['staff'],'voice':r['voice'],'onset':r['onset'],'duration':r['duration'],'pitch':[r['step'],r['alter'],r['octave']],'owned_whole_partner':r['owned_whole_partner']})
    pending=target.with_suffix('.pending.musicxml');ET.ElementTree(root).write(pending,encoding='utf-8',xml_declaration=True);actual=ET.parse(pending).getroot();restored=copy.deepcopy(actual)
    for p,r,gap in tasks:
        restored.findall('part/measure')[p['measure']-1][gap['child_index']]=copy.deepcopy(gap['node'])
    assert semantic(restored)==semantic(before),'Existing XML note/rest/expression/direction content changed'
    old=read(before);new=read(actual);added_nodes={id(actual.findall('part/measure')[p['measure']-1][gap['child_index']])for p,r,gap in tasks};existing=[n for n in new if id(n['node'])not in added_nodes];assert [identity(n)for n in existing]==[identity(n)for n in old];assert len(new)==len(old)+len(changes)
    events_before=analyze(candidate)[1];events_after=analyze(pending)[1];counter=lambda ee:collections.Counter(json.dumps(e,sort_keys=True)for e in ee);assert not(counter(events_before)-counter(events_after)),'Existing note/rest events changed';assert sum((counter(events_after)-counter(events_before)).values())==len(changes)
    pending.replace(target);return {'changes':changes,'reference_used':False,'all_existing_pitched_notes_and_rest_fields_preserved':True,'all_existing_xml_content_preserved_except_empty_forward_replacement':True,'no_expression_children_copied_or_reassigned':True,'source_inputs_revalidated':True,'candidate_sha256':sha(target),'general_goal_complete':False}
