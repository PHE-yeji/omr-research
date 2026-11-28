"""Apply a complete physical-role clock while preserving source note content."""
import collections,copy,hashlib,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm'),str(ROOT.parent/'optimal-omr/scripts')]
from source_temporal_notes import read as read_notes
from normalize_musicxml import normalize
from xml_events import analyze
from source_clock import replay
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord','clef']
def source_beam_marks(proposal):
    """Join only source-proved edges, independently for each beam level and lane."""
    rows={r['ordinal']:r for r in proposal['source_rows']}
    if len(rows)!=len(proposal['source_rows']):raise ValueError('duplicate_source_beam_ordinal')
    lane=lambda r:(r['role'],r['staff'],r['value']['up'])
    edges=collections.defaultdict(set)
    for group in proposal['source_rails']:
        ids=group['ordinals'];count=group['stack']['count']
        if len(ids)<2 or len(set(ids))!=len(ids)or any(i not in rows for i in ids):raise ValueError('invalid_source_beam_members')
        members=sorted((rows[i]for i in ids),key=lambda r:r['x'])
        if len({lane(r)for r in members})!=1:raise ValueError('source_beam_lane_conflict')
        if not isinstance(count,int)or count<1 or any(r['value']['beam_level']<count for r in members):raise ValueError('source_beam_level_conflict')
        for a,b in zip(members,members[1:]):
            if a['x']>=b['x']or F(a['onset'])+F(a['duration'])!=F(b['onset']):raise ValueError('source_beam_nonconsecutive_attacks')
            for level in range(1,count+1):edges[(lane(a),level)].add((a['ordinal'],b['ordinal']))
    marks=collections.defaultdict(dict)
    for (key,level),pairs in edges.items():
        graph=collections.defaultdict(set)
        for a,b in pairs:graph[a].add(b);graph[b].add(a)
        pending=set(graph)
        while pending:
            todo=[min(pending)];component=set()
            while todo:
                i=todo.pop()
                if i in component:continue
                component.add(i);todo.extend(graph[i]-component)
            pending-=component;ordered=sorted(component,key=lambda i:rows[i]['x'])
            if len(pairs.intersection(zip(ordered,ordered[1:])))!=len(ordered)-1 or any(len(graph[i])>2 for i in ordered):raise ValueError('source_beam_branch_or_skipped_member')
            for j,i in enumerate(ordered):marks[i][level]='begin'if j==0 else'end'if j==len(ordered)-1 else'continue'
    return marks

def apply(plan,candidate,target):
    candidate,target=Path(candidate),Path(target);assert candidate.resolve()!=target.resolve();root=ET.parse(candidate).getroot();primary=ET.parse(plan['primary']).getroot();baseline=read_notes(primary);current=read_notes(root);before=analyze(candidate)[1];changes=[];withheld=[];accepted=[];removed_rest_events={}
    for proposal in plan['proposals']:
        for r in proposal['source_inputs']:assert sha(r['path'])==r['sha256'],'Source inputs changed'
        mi=proposal['measure'];a=[(i,n)for i,n in enumerate(baseline)if n['measure']==mi];b=[n for n in current if n['measure']==mi]
        signature=lambda n:tuple(n[k]for k in FIELDS)+(n['node'].findtext('type'),len(n['node'].findall('dot')),ET.tostring(n['node'].find('time-modification'),encoding='unicode')if n['node'].find('time-modification')is not None else None)
        voices={n['voice']for i,n in a}
        if len(a)!=len(b)or collections.Counter(signature(n)for i,n in a)!=collections.Counter(signature(n)for n in b)or any([signature(n)for i,n in a if n['voice']==voice]!=[signature(n)for n in b if n['voice']==voice]for voice in voices):
            withheld.append({'measure':mi,'reason':'current_note_order_or_identity_changed'});continue
        if {i for i,n in a}!={r['baseline_ordinal']for r in proposal['source_rows']}:
            withheld.append({'measure':mi,'reason':'incomplete_note_inventory'});continue
        if any(r['source_note']!={k:baseline[r['baseline_ordinal']][k]for k in r['source_note']}for r in proposal['source_rows']):raise AssertionError('Plan note identities changed')
        oldm=primary.findall('part/measure')[mi-1];newm=root.findall('part/measure')[mi-1]
        if any(c.tag not in ['attributes','print','note','backup','forward','barline']for c in newm):
            withheld.append({'measure':mi,'reason':'current_context_attachment_not_proved'});continue
        def clean_xml(node):
            node=copy.deepcopy(node)
            for c in node.iter():
                if c.text is not None and not c.text.strip():c.text=None
                if c.tail is not None and not c.tail.strip():c.tail=None
            return ET.tostring(node)
        if [clean_xml(n)for n in newm.findall('attributes')]!=[clean_xml(n)for n in oldm.findall('attributes')]:
            withheld.append({'measure':mi,'reason':'current_attribute_inventory_changed'});continue
        actual_mid=[c for j,c in enumerate(newm)if c.tag=='attributes'and any(q.tag in ['note','backup','forward']for q in list(newm)[:j])]
        if [clean_xml(n)for n in actual_mid]!=[clean_xml(ET.fromstring(e['xml']))for e in proposal['source_clef_events']]:
            withheld.append({'measure':mi,'reason':'source_clef_events_do_not_cover_current_attributes'});continue
        current_times=[r for r in analyze(candidate)[0]['time_changes']if r['measure_index']<=mi]
        if not current_times or not str(current_times[-1]['beats']).isdigit()or not str(current_times[-1]['beat_type']).isdigit()or F(int(current_times[-1]['beats'])*4,int(current_times[-1]['beat_type']))!=F(proposal['source_bar_length']):
            withheld.append({'measure':mi,'reason':'current_meter_context_changed'});continue
        restfields=['staff','voice','onset','duration','type','dots','grace','actual_notes','normal_notes']
        expectedrests=collections.Counter(tuple(e[k]for k in restfields)for e in analyze(Path(plan['primary']))[1]if e['measure_index']==mi and e['rest'])
        actualrests=collections.Counter(tuple(e[k]for k in restfields)for e in before if e['measure_index']==mi and e['rest'])
        if expectedrests!=actualrests:
            withheld.append({'measure':mi,'reason':'rest_inventory_changed'});continue
        arests=[n for n in oldm.findall('note')if n.find('rest')is not None];brests=[n for n in newm.findall('note')if n.find('rest')is not None]
        if len(arests)!=len(brests)or len(arests)!=len(proposal['source_rests'])+len(proposal['omitted_generator_rests']):
            withheld.append({'measure':mi,'reason':'rest_count_changed'});continue
        by_signature=collections.defaultdict(list)
        for n in b:by_signature[signature(n)].append(n['node'])
        bindings={i:copy.deepcopy(by_signature[signature(n)].pop(0))for i,n in a};restbindings={};used=set();valid=True
        tagged=replay(json.loads(Path(proposal['source_inputs'][2]['path']).read_text()),[]).findall('part/measure')[mi-1]
        tagged_rests=[node for node in tagged.findall('note')if node.find('rest')is not None]
        assert len(tagged_rests)==len(arests)
        expected_rest_rows=[e for e in analyze(Path(plan['primary']))[1]if e['measure_index']==mi and e['rest']]
        actual_rest_rows=[e for e in before if e['measure_index']==mi and e['rest']]
        rsig=lambda e:tuple(e[k]for k in restfields)
        token_rest_identity={int(node.get('omr-clock-token').split(':')[1]):rsig(event)for node,event in zip(tagged_rests,expected_rest_rows)if node.get('omr-clock-token')}
        for rr in proposal['source_rests']:
            expected_identity=token_rest_identity.get(rr['token_index'])
            options=[i for i,n in enumerate(brests)if i not in used and rsig(actual_rest_rows[i])==expected_identity and n.findtext('staff','1')==rr['staff']and n.findtext('type')==rr['type']]
            if len(options)!=1:valid=False;break
            i=options[0];used.add(i);restbindings[rr['token_index']]=copy.deepcopy(brests[i])
        removed_events=[]
        for omitted in proposal['omitted_generator_rests']:
            expected_identity=token_rest_identity.get(omitted['token_index'])
            options=[i for i,n in enumerate(brests)if i not in used and rsig(actual_rest_rows[i])==expected_identity]
            if len(options)!=1:valid=False;break
            i=options[0];node=brests[i]
            if node.attrib or any(c.tag not in ['rest','duration','voice','type','dot','staff','notations']for c in node)or any(len(c)for c in node.findall('notations')):valid=False;break
            assert omitted['token']['pitch']=='_' and omitted['token']['rhythm'].startswith('note') and not omitted['source_absence']['candidates'] and omitted['independently_blank_region']['accepted']
            used.add(i);removed_events.append(actual_rest_rows[i])
        if len(used)!=len(brests):valid=False
        if not valid:withheld.append({'measure':mi,'reason':'rest_identity_or_protected_content_conflict'});continue
        removed_rest_events[mi]=removed_events
        bybase=collections.defaultdict(list)
        for r in proposal['source_rows']:bybase[r['baseline_ordinal']].append(r)
        for index,roles in bybase.items():
            if len(roles)==1:assert not roles[0]['new_source_role'];continue
            assert len(roles)==2 and sum(r['new_source_role']for r in roles)==1
            assert len({r['head_id']for r in roles})==1 and {r['value']['up']for r in roles}=={True,False}
            assert len([r for r in roles if r['value']['beam_level']>0])==1 and len([r for r in roles if r['type']=='quarter'and r['value']['beam_level']==0])==1
            assert bindings[index].find('tie')is None and not any(len(n)for n in bindings[index].findall('notations'))
        try:source_beam_marks(proposal)
        except ValueError as e:
            withheld.append({'measure':mi,'reason':str(e)});continue
        accepted.append((proposal,bindings,restbindings))
    if not accepted:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':withheld,'reference_used':False}
    grid=math.lcm(*(int(n.text)for n in root.findall('part/measure/attributes/divisions')),*(F(r[k]).denominator for p,_,_ in accepted for r in p['source_rows']+p['source_rests']for k in ['onset','duration']))
    division=1
    for m in root.findall('part/measure'):
        for c in m:
            if c.tag=='attributes'and c.findtext('divisions'):division=int(c.findtext('divisions'))
            for n in c.iter():
                if n.tag in ['duration','offset']and n.text:
                    v=F(n.text)*grid/division;assert v.denominator==1;n.text=str(int(v))
                elif n.tag=='divisions':n.text=str(grid)
    changed_indices={p['measure']for p,_,_ in accepted}
    unchanged_measures={mi:copy.deepcopy(m)for mi,m in enumerate(root.findall('part/measure'),1)if mi not in changed_indices}
    for p,bindings,restbindings in accepted:
        mi=p['measure'];m=root.findall('part/measure')[mi-1];streams=collections.defaultdict(list);marks=collections.defaultdict(dict)
        marks=source_beam_marks(p)
        for r in p['source_rows']+p['source_rests']:
            if r.get('new_source_role'):
                node=ET.Element('note');source=bindings[r['baseline_ordinal']]
                node.append(copy.deepcopy(source.find('pitch')))
                ET.SubElement(node,'type').text=r['type']
                for _ in range(r['dots']):ET.SubElement(node,'dot')
                ET.SubElement(node,'staff').text=r['staff']
            else:node=copy.deepcopy(restbindings[r['token_index']]if r.get('rest')else bindings[r['baseline_ordinal']])
            for tag in ['chord','duration','voice','type','dot','beam','stem']:
                for n in node.findall(tag):node.remove(n)
            ET.SubElement(node,'type').text=r['type']
            for _ in range(r['dots']):ET.SubElement(node,'dot')
            ET.SubElement(node,'duration').text=str(int(F(r['duration'])*grid));ET.SubElement(node,'voice').text=str(r['role']+1)
            if not r.get('rest'):
                ET.SubElement(node,'stem').text='up'if r['value']['up']else'down'
                for level,text in sorted(marks[r['ordinal']].items()):ET.SubElement(node,'beam',number=str(level)).text=text
            streams[r['role']].append((F(r['onset']),r['x'],node,r))
        prefix=[c for j,c in enumerate(m)if c.tag=='print'or c.tag=='attributes'and not any(q.tag in ['note','backup','forward']for q in list(m)[:j])];tail=[c for c in m if c.tag=='barline'];children=prefix;cursor=F(0);timeline=[]
        for role,rows in streams.items():
            for onset,x,node,r in rows:timeline.append((onset,1,role,x,node))
        for j,event in enumerate(p['source_clef_events']):timeline.append((F(event['onset']),0,min(streams),j,ET.fromstring(event['xml'])))
        for onset,kind,role,x,node in sorted(timeline,key=lambda r:(r[2],r[0],r[1],r[3])):
            if onset!=cursor:
                movement=ET.Element('backup'if onset<cursor else'forward');ET.SubElement(movement,'duration').text=str(int(abs(onset-cursor)*grid));children.append(movement);cursor=onset
            children.append(node)
            if kind:cursor+=F(int(node.findtext('duration')),grid)
        assert cursor==F(p['source_bar_length'])
        m[:]=children+tail;changes.append({'measure':mi,'notes':len(p['source_rows']),'rests':len(p['source_rests']),'independently_proved_length':p['source_bar_length'],'source_roles':3,'note_onset_changes':len(p['changed_note_ordinals']),'paired_existing_roles':p['paired_existing_roles'],'source_clef_onsets':[e['onset']for e in p['source_clef_events']]})
    raw=target.with_suffix('.raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True);normalize(raw,target)
    normalized=ET.parse(target);part=normalized.getroot().find('part');mm=part.findall('measure')
    for mi,saved in unchanged_measures.items():
        index=list(part).index(mm[mi-1]);part.remove(mm[mi-1]);part.insert(index,saved)
    normalized.write(target,encoding='utf-8',xml_declaration=True)
    after=analyze(target)[1];ignore={'onset','voice','chord','accidental'}
    keys=sorted(set(before[0])-ignore);counter=lambda ee:collections.Counter(tuple(e[k]for k in keys)for e in ee)
    expected=counter(before);pitched_primary=[e for e in analyze(Path(plan['primary']))[1]if not e['rest']]
    for proposal,_,_ in accepted:
        for r in proposal['source_rows']:
            assert not r['new_source_role']
            old=copy.deepcopy(pitched_primary[r['baseline_ordinal']]);expected[tuple(old[k]for k in keys)]-=1
            new=copy.deepcopy(old);new.update(duration=r['duration'],type=r['type'],dots=r['dots']);expected[tuple(new[k]for k in keys)]+=1
        for event in removed_rest_events[proposal['measure']]:expected[tuple(event[k]for k in keys)]-=1
    assert +expected==counter(after),'Only complete-source values and absent generator rests may change'
    changed={p['measure']for p,_,_ in accepted};assert [r for r in before if r['measure_index']not in changed]==[r for r in after if r['measure_index']not in changed]
    def semantic_bytes(node):
        node=copy.deepcopy(node)
        for e in node.iter():
            if e.text is not None and not e.text.strip():e.text=None
            if e.tail is not None and not e.tail.strip():e.tail=None
        return ET.tostring(node)
    protected=lambda node:collections.Counter(semantic_bytes(c)for c in node if c.tag not in ['chord','duration','voice','type','dot','beam','stem','accidental'])
    final_notes=read_notes(ET.parse(target).getroot())
    for proposal,bindings,restbindings in accepted:
        for r in proposal['source_rows']:
            original=baseline[r['baseline_ordinal']]
            matches=[n for n in final_notes if n['measure']==proposal['measure']and n['staff']==r['staff']and n['voice']==str(r['role']+1)and n['onset']==r['onset']and n['duration']==r['duration']and all(n[k]==original[k]for k in ['step','alter','octave'])]
            assert len(matches)==1 and protected(matches[0]['node'])==protected(bindings[r['baseline_ordinal']]),'Surviving pitch/expression content changed'
    return {'changes':changes,'withheld':withheld,'pitch_staff_note_count_preserved':True,'all_retained_pitch_expression_children_preserved':True,'only_proved_values_and_schedule_changed':True,'source_clef_events_preserved_at_actual_onsets':True,'both_existing_shared_roles_retained':True,'removed_unpitched_generator_rest_events':removed_rest_events,'unrelated_measures_events_preserved':True,'reference_used':False,'candidate_sha256':sha(target)}
