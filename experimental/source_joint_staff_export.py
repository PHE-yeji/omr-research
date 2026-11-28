"""Serialize one jointly proved event clock while preserving written values."""
import collections,copy,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_joint_staff_clock import plan as replan,FIELDS
from source_temporal_notes import read
from source_actual_rests import events as rests
from source_multirole_export import floating_events
from source_counterstem_export import semantic
from source_document_ties import sha
from normalize_musicxml import normalize
from xml_events import analyze

def protected(node):
    n=copy.deepcopy(node)
    for tag in['grace','pitch','accidental','duration','voice','staff','type','dot','stem','beam']:
        for c in n.findall(tag):n.remove(c)
    return semantic(n)

def beam_marks(p):
    rr=p['source_rows'];result={};remaining={h for b in p['source_rails']for h in b['source_role_ids']}
    while remaining:
        group={min(remaining)}
        while True:
            added=group|{h for b in p['source_rails']if group&set(b['source_role_ids'])for h in b['source_role_ids']}
            if added==group:break
            group=added
        remaining-=group;members=sorted([r for r in rr if r['id']in group],key=lambda r:r['x']);levels={r['value']['beam_level']for r in members}
        if len(levels)!=1:raise ValueError('mixed_beam_levels_unproved')
        level=next(iter(levels))
        for j,r in enumerate(members):result[r['ordinal']]={str(k):'begin'if j==0 else'end'if j==len(members)-1 else'continue'for k in range(1,level+1)}
    return result

def apply(plan,candidate,target):
    candidate,target=Path(candidate),Path(target);assert candidate.resolve()!=target.resolve()
    nochange=lambda reason:({'changes':[],'withheld':[{'reason':reason}],'reference_used':False})
    if not plan.get('proposals'):target.write_bytes(candidate.read_bytes());return nochange('no_source_proposal')
    for r in plan['source_inputs']:assert sha(r['path'])==r['sha256'],'Source changed'
    if sha(candidate)!=plan['candidate_sha256']:target.write_bytes(candidate.read_bytes());return nochange('candidate_changed_or_already_applied')
    if replan(**{k:Path(v)for k,v in plan['inference_inputs'].items()},candidate=candidate)!=plan:target.write_bytes(candidate.read_bytes());return nochange('plan_differs_from_original_source_replay')
    root=ET.parse(candidate).getroot();old=read(root);old_rest=rests(root);bymeasure=collections.defaultdict(list);changed={};grace_changes={};rest_changes={};removed={};marks={}
    for p in plan['proposals']:
        mi=p['measure'];expected={i for i,n in enumerate(old)if n['measure']==mi};owned={r['ordinal']for r in p['source_rows']};grace_owned={r['ordinal']for r in p['source_graces']}
        if owned&grace_owned or owned|grace_owned!=expected or len(owned)!=len(p['source_rows'])or len(grace_owned)!=len(p['source_graces']):target.write_bytes(candidate.read_bytes());return nochange('source_membership_not_exact')
        for r in p['source_rows']:
            n=old[r['ordinal']]
            if any(n[k]!=r['source_note'][k]for k in FIELDS):target.write_bytes(candidate.read_bytes());return nochange('retained_node_identity_changed')
            changed[r['ordinal']]=r
            if r['duration']!=n['duration']or r['new_pitch']!=[n[k]for k in['step','alter','octave']]or(r['value']['type'],r['value']['dots'])!=(n['node'].findtext('type'),len(n['node'].findall('dot'))):target.write_bytes(candidate.read_bytes());return nochange('written_value_or_pitch_change_forbidden')
        for gr in p['source_graces']:
            n=old[gr['ordinal']]
            if not n['grace']or any(n[k]!=gr['source_note'][k]for k in FIELDS):target.write_bytes(candidate.read_bytes());return nochange('grace_original_identity_changed')
            grace_changes[gr['ordinal']]=gr
        for rr in p['source_rest_targets']:rest_changes[mi,rr['index']]=rr
        marks.update(beam_marks(p));bymeasure[mi].append(p)
    grid=math.lcm(*(int(d.text)for d in root.findall('part/measure/attributes/divisions')),*[F(r['duration']).denominator for r in changed.values()],*[F(r['onset']).denominator for r in changed.values()]);oldindex={id(n['node']):i for i,n in enumerate(old)};division=1;changes=[]
    for mi,m in enumerate(root.findall('part/measure'),1):
        if mi not in bymeasure:
            for d in m.findall('attributes/divisions'):division=int(d.text)
            continue
        cursor=F(0);previous=None;last=F(0);streams=collections.defaultdict(list);prefix=[];extras=[];tail=[];end=F(0);seen=False;valid=True;rest_index=0
        for order,c in enumerate(m):
            node=copy.deepcopy(c)
            if c.tag=='attributes':
                if seen and any(q.tag!='divisions'for q in c):valid=False;break
                if c.findtext('divisions'):division=int(c.findtext('divisions'));node.find('divisions').text=str(grid)
                prefix.append(node);continue
            if c.tag in['backup','forward']:
                seen=True
                if c.attrib or any(q.tag not in['duration','voice','staff']or q.attrib or len(q)for q in c):valid=False;break
                cursor+=F(int(c.findtext('duration')),division)*(-1 if c.tag=='backup'else 1);continue
            if c.tag=='note':
                seen=True;chord=c.find('chord')is not None;grace=c.find('grace')is not None;onset=last if chord else cursor;duration=F(int(c.findtext('duration','0')),division)
                if not chord:last=onset
                if not chord and not grace:cursor+=duration
                ordinal=oldindex.get(id(c));r=changed.get(ordinal)
                if ordinal in removed:continue
                voice=c.findtext('voice','1');staff=c.findtext('staff','1');wanted_onset=onset;wanted_duration=F(0)if grace else duration;wanted_order=order
                if ordinal in grace_changes:
                    gr=grace_changes[ordinal];voice=gr['voice'];staff=gr['staff'];wanted_onset=F(gr['onset']);wanted_duration=F(0)
                    wanted_order=next(j for j,q in enumerate(m)if q is old[gr['anchor_ordinal']]['node'])-.5
                    for tag in['voice','staff','stem']:
                        for q in node.findall(tag):node.remove(q)
                    ET.SubElement(node,'voice').text=voice;ET.SubElement(node,'staff').text=staff;ET.SubElement(node,'stem').text=gr['stem']
                if c.find('rest')is not None:
                    rr=rest_changes.get((mi,rest_index));rest_index+=1
                    if rr:
                        assert rr['duration']==str(duration)and rr['staff']==staff
                        voice=rr['voice'];wanted_onset=F(rr['onset']);node.find('voice').text=voice
                if r:
                    voice=r['voice'];staff=r['staff'];wanted_onset=F(r['onset']);wanted_duration=F(r['duration']);v=r['value']
                    for tag in['grace','duration','voice','staff','type','dot','stem','beam']:
                        for q in node.findall(tag):node.remove(q)
                    pitch=node.find('pitch');step,alter,octave=r['new_pitch'];pitch.find('step').text=step;pitch.find('octave').text=str(octave);oldalter=pitch.find('alter')
                    if oldalter is not None:pitch.remove(oldalter)
                    if alter:ET.SubElement(pitch,'alter').text=str(alter)
                    if r['new_pitch']!=[r['source_note'][k]for k in['step','alter','octave']]:
                        for q in node.findall('accidental'):node.remove(q)
                    ET.SubElement(node,'duration').text=str(int(wanted_duration*grid));ET.SubElement(node,'voice').text=voice;ET.SubElement(node,'type').text=v['type'];ET.SubElement(node,'staff').text=staff
                    for _ in range(v['dots']):ET.SubElement(node,'dot')
                    if v['stem']:ET.SubElement(node,'stem').text=v['stem']['direction']
                    for level,text in marks.get(ordinal,{}).items():ET.SubElement(node,'beam',number=level).text=text
                elif node.find('duration')is not None:node.find('duration').text=str(int(duration*grid))
                if chord:
                    if previous is None or previous['onset']!=wanted_onset or previous['voice']!=voice:valid=False;break
                    previous['nodes'].append(node)
                else:
                    previous={'onset':wanted_onset,'duration':wanted_duration,'order':wanted_order,'nodes':[node],'voice':voice,'staff':staff};streams[voice].append(previous)
                end=max(end,wanted_onset+wanted_duration);continue
            if c.tag=='barline':tail.append(node);continue
            if c.tag=='print'and cursor==0:prefix.append(node);continue
            if node.findtext('offset')is not None:node.find('offset').text=str(int(F(node.findtext('offset'))*grid/division))
            if node.tag in['direction','harmony']:
                absolute=cursor+F(node.findtext('offset','0'))/grid;offset=node.find('offset')
                if offset is None and absolute:offset=ET.SubElement(node,'offset')
                if offset is not None:offset.text=str(int(absolute*grid))
                extras.append({'onset':F(0),'order':order,'node':node,'staff':node.findtext('staff','1')})
            else:extras.append({'onset':cursor,'order':order,'node':node,'staff':node.findtext('staff','1')})
        if not valid:target.write_bytes(candidate.read_bytes());return nochange('temporal_metadata_or_crossvoice_chord_protected')
        attr=ET.Element('attributes');ET.SubElement(attr,'divisions').text=str(grid);prefix.insert(0,attr);voices=sorted(streams,key=lambda v:(int(v)if v.isdigit()else 999,v))
        for e in extras:
            options=[v for v in voices if any(a['staff']==e['staff']for a in streams[v])];voice=e['node'].findtext('voice');streams[voice if voice in streams else options[0]if options else voices[0]].append(e)
        children=prefix;cursor=F(0)
        def jump(onset,voice,staff):
            nonlocal cursor
            if cursor!=onset:
                move=ET.Element('forward'if onset>cursor else'backup');ET.SubElement(move,'duration').text=str(int(abs(onset-cursor)*grid))
                if onset>cursor:ET.SubElement(move,'voice').text=voice;ET.SubElement(move,'staff').text=staff
                children.append(move);cursor=onset
        for voice in voices:
            jump(F(0),voice,streams[voice][0]['staff'])
            for a in sorted(streams[voice],key=lambda a:(a['onset'],a['order'])):
                jump(a['onset'],voice,a['staff'])
                if 'nodes'in a:children.extend(a['nodes']);cursor+=a['duration']
                else:children.append(a['node'])
        jump(end,voices[-1],streams[voices[-1]][0]['staff']);children.extend(tail);reset=ET.Element('attributes');ET.SubElement(reset,'divisions').text=str(division);children.append(reset);m[:]=children
        changes.append({'measure':mi,'retained_source_roles':sum(len(p['source_rows'])for p in bymeasure[mi]),'regular_timing_or_voice_changes':[i for i,r in changed.items()if old[i]['measure']==mi and(r['onset'],r['voice'])!=(old[i]['onset'],old[i]['voice'])],'grace_anchor_changes':[i for i,r in grace_changes.items()if old[i]['measure']==mi],'rest_timing_or_voice_changes':[index for (measure,index),rr in rest_changes.items()if measure==mi and(rr['voice'],rr['onset'])!=(old_rest[mi][index]['voice'],old_rest[mi][index]['onset'])]})
    pending=target.with_suffix('.pending.musicxml');raw=target.with_suffix('.raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True);normalize(raw,pending);newroot=ET.parse(pending).getroot();new=read(newroot);assert len(new)==len(old)-len(removed);index=collections.defaultdict(list)
    for n in new:index[tuple(n[k]for k in FIELDS)].append(n)
    for i,n in enumerate(old):
        if i in removed:continue
        identity={k:n[k]for k in FIELDS};r=changed.get(i)
        if r:identity.update(onset=r['onset'],duration=r['duration'],staff=r['staff'],voice=r['voice'],step=r['new_pitch'][0],alter=r['new_pitch'][1],octave=r['new_pitch'][2],grace=False)
        gr=grace_changes.get(i)
        if gr:identity.update(onset=gr['onset'],voice=gr['voice'],staff=gr['staff'])
        matched=index[tuple(identity[k]for k in FIELDS)];assert len(matched)==1,(i,identity)
        if r or gr:assert protected(n['node'])==protected(matched[0]['node']),'Retained expression changed'
        else:assert semantic(n['node'])==semantic(matched[0]['node']),'Unrelated pitched note changed'
        if gr:
            assert semantic(n['node'].find('grace'))==semantic(matched[0]['node'].find('grace'))
            assert semantic(n['node'].find('pitch'))==semantic(matched[0]['node'].find('pitch'))
            assert(n['node'].findtext('type'),len(n['node'].findall('dot')))==(matched[0]['node'].findtext('type'),len(matched[0]['node'].findall('dot')))
    assert floating_events(ET.parse(candidate).getroot())==floating_events(newroot),'Direction/harmony absolute positions changed'
    after_rest=rests(newroot)
    def protected_rest(node):
        node=copy.deepcopy(node)
        for q in node.findall('voice'):node.remove(q)
        return semantic(node)
    assert set(old_rest)==set(after_rest)
    for mi,rr in old_rest.items():
        assert len(rr)==len(after_rest[mi])
        for index,r in enumerate(rr):
            expected={k:r[k]for k in['staff','voice','onset','duration','type','dots','grace']};target_rest=rest_changes.get((mi,index))
            if target_rest:expected.update(voice=target_rest['voice'],onset=target_rest['onset'])
            assert expected=={k:after_rest[mi][index][k]for k in expected}
            assert protected_rest(r['node'])==protected_rest(after_rest[mi][index]['node'])
    pending.replace(target);return {'changes':changes,'reference_used':False,'all_old_notes_rests_and_expressions_preserved':True,'all_written_note_types_dots_and_durations_preserved':True,'grace_zero_symbolic_duration_and_attributes_preserved':True,'no_fixed_grace_performance_time_or_unprinted_ratio':True,'candidate_sha256':sha(target)}
