"""Apply source-owned dotted-note edits, preserving other durations and gaps."""
import collections,copy,hashlib,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_temporal_notes import read
from source_actual_rests import events as rests
from source_counterstem_export import semantic
from normalize_musicxml import normalize
from xml_events import analyze
from source_quantized_clock import VALUES
from source_dotted_note_reflow import plan as replan
from source_multirole_export import floating_events
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def protected(node):
    node=copy.deepcopy(node)
    for tag in['duration','type','dot']:
        for child in node.findall(tag):node.remove(child)
    return semantic(node)
def apply(plan,candidate,target):
    candidate,target=Path(candidate),Path(target);assert candidate.resolve()!=target.resolve()
    if not plan.get('proposals'):
        target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[],'review':plan.get('review',[]),'reference_used':False,'abstained_without_mutating_candidate':True}
    for source in plan['source_inputs']:assert sha(source['path'])==source['sha256'],'Source changed'
    if sha(candidate)!=plan['candidate_sha256']:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'candidate_changed_or_already_applied'}]}
    verified=replan(**{k:Path(v)for k,v in plan['inference_inputs'].items()},candidate=candidate)
    if verified!=plan:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'plan_differs_from_original_source_replay'}],'reference_used':False}
    root=ET.parse(candidate).getroot();old=read(root);before=analyze(candidate)[1];changed={};withheld=[];accepted=[]
    for p in plan['proposals']:
        rr=p['rows'];voice=p['voice'];mi=p['measure'];actual=[i for i,n in enumerate(old)if n['measure']==mi and n['voice']==voice];valid=True
        if not p['physical_lane_inventory_proved']or not p['existing_other_note_durations_ratios_and_gaps_preserved']or {r['ordinal']for r in rr}!=set(actual)or len({r['head_id']for r in rr})!=len(rr):valid=False
        delta=F(0);old_end=F(0)
        for r in sorted(rr,key=lambda r:r['x']):
            n=old[r['ordinal']]
            if any(n[k]!=r['source_note'][k]for k in FIELDS)or n['grace']or n['chord']or F(r['onset'])!=F(n['onset'])+delta or F(r['old_gap'])!=F(n['onset'])-old_end or F(r['old_gap'])<0:valid=False
            value=r['value'];changed_value=(value['type'],value['dots'])!=(n['node'].findtext('type'),len(n['node'].findall('dot')))
            expected=VALUES[value['type']]*(F(3,2)if value['dots']else 1)if changed_value else F(n['duration'])
            if changed_value!=r['written_value_changed']or F(r['duration'])!=expected:valid=False
            if changed_value and(not r['owned_dot_reader']or(value['type'],value['dots'])!=('quarter',1)or n['node'].find('time-modification')is not None or n['node'].find('beam')is not None):valid=False
            delta+=F(r['duration'])-F(n['duration']);old_end=F(n['onset'])+F(n['duration'])
        if str(delta)!=p['duration_delta']:valid=False
        seen=False
        for c in root.findall('part/measure')[mi-1]:
            if c.tag in ['note','backup','forward']:
                seen=True
                if c.tag in ['backup','forward']and(c.attrib or any(q.tag not in ['duration','voice','staff']or q.attrib or len(q)for q in c)):valid=False
            elif c.tag=='attributes'and seen and any(q.tag!='divisions'for q in c):valid=False
        if not valid:withheld.append({'measure':mi,'voice':voice,'reason':'source_lane_identity_clock_or_numeric_proof_conflict'});continue
        accepted.append(p)
        for r in rr:changed[r['ordinal']]=r
    if not accepted:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':withheld,'reference_used':False}
    grid=math.lcm(*(int(d.text)for d in root.findall('part/measure/attributes/divisions')),*[F(r['duration']).denominator for r in changed.values()],*[F(r['onset']).denominator for r in changed.values()]);oldindex={id(n['node']):i for i,n in enumerate(old)};division=1;unchanged={i:copy.deepcopy(m)for i,m in enumerate(root.findall('part/measure'),1)if i not in{p['measure']for p in accepted}}
    for mi,m in enumerate(root.findall('part/measure'),1):
        if mi in unchanged:
            for d in m.findall('attributes/divisions'):division=int(d.text)
            continue
        cursor=F(0);last=F(0);streams=collections.defaultdict(list);extras=[];prefix=[];tail=[];previous=None;end=F(0)
        for order,child in enumerate(list(m)):
            if child.tag in['backup','forward']:cursor+=F(int(child.findtext('duration')),division)*(-1 if child.tag=='backup'else 1);continue
            node=copy.deepcopy(child)
            if child.tag=='attributes':
                if child.findtext('divisions'):division=int(child.findtext('divisions'));node.find('divisions').text=str(grid)
                if cursor==0:prefix.append(node)
                else:extras.append({'onset':cursor,'order':order,'node':node,'staff':next((c.get('number','1')for c in node.findall('clef')),'1')})
                continue
            if child.tag=='note':
                chord=child.find('chord')is not None;grace=child.find('grace')is not None;onset=last if chord else cursor
                if not chord:last=onset
                duration=F(int(child.findtext('duration','0')),division);voice=child.findtext('voice','1');staff=child.findtext('staff','1');ordinal=oldindex.get(id(child));row=changed.get(ordinal);wanted_onset=F(row['onset'])if row else onset;wanted_duration=F(row['duration'])if row else duration
                if node.find('duration')is not None:node.find('duration').text=str(int(wanted_duration*grid))
                if row and row['written_value_changed']:
                    for tag in ['type','dot']:
                        for c in node.findall(tag):node.remove(c)
                    ET.SubElement(node,'type').text=row['value']['type']
                    for _ in range(row['value']['dots']):ET.SubElement(node,'dot')
                if chord:
                    if previous is None or previous['onset']!=wanted_onset or previous['voice']!=voice:raise ValueError('Cross-voice chord identity unproved')
                    previous['nodes'].append(node)
                else:
                    previous={'onset':wanted_onset,'duration':F(0)if grace else wanted_duration,'order':order,'nodes':[node],'voice':voice,'staff':staff};streams[voice].append(previous)
                end=max(end,wanted_onset+wanted_duration)
                if not chord and not grace:cursor+=duration
                continue
            if child.tag=='barline':tail.append(node);continue
            if child.tag=='print'and cursor==0:prefix.append(node);continue
            if node.findtext('offset')is not None:node.find('offset').text=str(int(F(node.findtext('offset'))*grid/division))
            if node.tag in ['direction','harmony']:
                absolute=cursor+F(node.findtext('offset','0'))/grid;offset=node.find('offset')
                if offset is None and absolute:offset=ET.SubElement(node,'offset')
                if offset is not None:offset.text=str(int(absolute*grid))
                extras.append({'onset':F(0),'order':order,'node':node,'staff':node.findtext('staff','1')})
            else:extras.append({'onset':cursor,'order':order,'node':node,'staff':node.findtext('staff','1')})
        # An interior divisions declaration contains only a unit conversion.
        # Restore previous units immediately after the changed measure so other
        # measures keep their original nodes and division semantics.
        attribute=ET.Element('attributes');ET.SubElement(attribute,'divisions').text=str(grid);prefix.insert(0,attribute)
        voices=sorted(streams,key=lambda v:(int(v)if v.isdigit()else 999,v))
        for extra in extras:
            explicit=extra['node'].findtext('voice');options=[v for v in voices if any(e['staff']==extra['staff']for e in streams[v])];streams[explicit if explicit in streams else options[0]if options else voices[0]].append(extra)
        children=prefix;now=F(0)
        def jump(wanted,voice,staff):
            nonlocal now
            if wanted!=now:
                c=ET.Element('forward'if wanted>now else'backup');ET.SubElement(c,'duration').text=str(int(abs(wanted-now)*grid))
                if wanted>now:ET.SubElement(c,'voice').text=voice;ET.SubElement(c,'staff').text=staff
                children.append(c);now=wanted
        for voice in voices:
            jump(F(0),voice,streams[voice][0]['staff'])
            for item in sorted(streams[voice],key=lambda e:(e['onset'],e['order'])):
                jump(item['onset'],voice,item['staff'])
                if 'nodes'in item:children.extend(item['nodes']);now+=item['duration']
                else:children.append(item['node'])
        jump(end,voices[-1],streams[voices[-1]][0]['staff']);children.extend(tail);reset=ET.Element('attributes');ET.SubElement(reset,'divisions').text=str(division);children.append(reset);m[:]=children
    final_target=target;target=target.with_suffix('.pending.musicxml');raw=final_target.with_suffix('.raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True);normalize(raw,target);newtree=ET.parse(target);new=read(newtree.getroot());assert len(old)==len(new);newby=collections.defaultdict(list)
    for n in new:newby[tuple(n[k]for k in FIELDS)].append(n)
    for i,n in enumerate(old):
        expected={k:n[k]for k in FIELDS};r=changed.get(i)
        if r:expected.update(onset=r['onset'],duration=r['duration'])
        matches=newby[tuple(expected[k]for k in FIELDS)];assert len(matches)==1,(i,expected)
        if r:assert protected(n['node'])==protected(matches[0]['node']),'Pitched content or expression changed'
        else:assert semantic(n['node'])==semantic(matches[0]['node']),'Other note changed'
        if r:
            expected_value=(r['value']['type'],r['value']['dots'])if r['written_value_changed']else(n['node'].findtext('type'),len(n['node'].findall('dot')))
            assert(matches[0]['node'].findtext('type'),len(matches[0]['node'].findall('dot')))==expected_value
    # Unit-conversion attributes may change through normalization; other
    # musical event inventories must remain exactly equal outside the lane.
    after=analyze(target)[1];excluded=lambda e:(e['measure_index'],e['voice'])in{(p['measure'],p['voice'])for p in accepted}and not e['rest'];counter=lambda ee:collections.Counter(json.dumps(e,sort_keys=True)for e in ee if not excluded(e));assert counter(before)==counter(after),'Other timed events changed'
    assert floating_events(ET.parse(candidate).getroot())==floating_events(newtree.getroot()),'Existing direction absolute positions changed'
    target.replace(final_target)
    return {'changes':[{'measure':p['measure'],'voice':p['voice'],'retained_pitched_notes':len(p['rows']),'source_owned_written_value_changes':[r['ordinal']for r in p['rows']if r['written_value_changed']],'duration_delta':p['duration_delta'],'changed_timing_ordinals':[r['ordinal']for r in p['rows']if(r['onset'],r['duration'])!=(r['source_note']['onset'],r['source_note']['duration'])],'all_other_timed_events_preserved':True}for p in accepted],'withheld':withheld,'reference_used':False,'no_pitched_notes_added_or_deleted':True,'all_old_expressions_and_absolute_directions_preserved':True,'other_beam_tuplet_meaning_not_certified':True,'candidate_sha256':sha(final_target)}
