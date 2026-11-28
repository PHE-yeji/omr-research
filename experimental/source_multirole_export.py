"""Apply a complete source chord schedule with a full existing-note bijection."""
import collections,copy,hashlib,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_temporal_notes import read
from source_actual_rests import events as rest_events,FIELDS as REST_FIELDS
from source_counterstem_export import semantic
from source_quantized_clock import VALUES
from normalize_musicxml import normalize,key_alter
from xml_events import analyze
from source_multirole_clock import plan as replan
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']
def protected(node,pitch_changed=False):
    node=copy.deepcopy(node)
    for tag in['chord','duration','voice','staff','type','dot','stem','beam','time-modification']+(['pitch','accidental']if pitch_changed else[]):
        for c in node.findall(tag):node.remove(c)
    return semantic(node)
def valid_pitch(r,p):
    old=r['source_note'];step,alter,octave=r['new_pitch']
    if r['geometry']['index']!=octave*7+'CDEFGAB'.index(step):return False
    if old is not None:return(step,alter,octave)==(old['step'],old['alter'],old['octave'])
    peer=next((q for q in p['source_rows']if q['id']==r.get('owned_peer')),None)
    if peer is None or peer['source_note']is None or r['new_pitch']!=peer['new_pitch']or r['staff']!=peer['staff']or r['onset']!=peer['onset']:return False
    if r['addition_kind']=='same_actual_body_other_stem':return r.get('physical_body_id')==peer.get('physical_body_id')and r['value']['stem']['direction']!=peer['value']['stem']['direction']
    return r['addition_kind']=='separate_same_pitch_hollow_body'and r.get('mixed_pair')==peer.get('mixed_pair')and r['shape_proof']['kind']=='half'and peer['shape_proof']['kind']=='filled'

def beam_marks(p):
    rows=p['source_rows'];marks=collections.defaultdict(dict);links=p['source_rails'];remaining={i for b in links for i in b['ordinals']}
    while remaining:
        comp={min(remaining)}
        while True:
            expanded=comp|{i for b in links if comp&set(b['ordinals'])for i in b['ordinals']}
            if expanded==comp:break
            comp=expanded
        remaining-=comp;rr=sorted([rows[i]for i in comp],key=lambda r:r['x']);values={r['value']['beam_level']for r in rr}
        if len(values)!=1 or any(r['value'].get('flag')for r in rr):raise ValueError('mixed_source_beam_requires_independent_hook_proof')
        level=next(iter(values))
        for j,r in enumerate(rr):
            for k in range(1,level+1):marks[r['id']][k]='begin'if j==0 else'end'if j==len(rr)-1 else'continue'
    expected={r['id']for r in rows if r['value']['beam_level']and not r['value'].get('flag')}
    if set(marks)!=expected:raise ValueError('incomplete_source_beam_coverage')
    return marks

def source_consistent(p):
    """Recheck physical membership and values, not only a claimed completeness bit."""
    rows=p['source_rows'];lookup={r['id']:r for r in rows};u=p['unit'];all_attacks=[]
    if any(not n['proof']['accepted']or not n['proof']['supported_head_exclusion']['accepted']or not n['proof']['actual_curve']['all_actual_component_columns_contiguous']for n in p['source_nonhead_exclusions']):return False
    if p['source_meters']and(len(p['source_meters'])!=2 or any(not m['accepted']for m in p['source_meters'])):return False
    if any(d['classification']['accepted']for group in p['source_full_beam_groups']for d in group['digit_candidates']):return False
    if any(not group.get('supported_digit_exclusion',{}).get('excluded',False)for group in p['source_full_beam_groups']):return False
    for r in rows:
        v=r['value'];levels={'eighth':1,'16th':2,'32nd':3,'64th':4}
        if v['beam_level']!=levels.get(v['type'],0)or v['dots']!=len(r['source_dots']):return False
        if r['new_pitch'][0]!=r['step']or r['new_pitch'][2]!=r['octave']or r['geometry']['index']!=r['octave']*7+'CDEFGAB'.index(r['step']):return False
        if v.get('flag')and(v['flag']['level']!=v['beam_level']or any(abs(v['flag']['source_stem'][k]-v['stem'][k])>.15*u for k in ['x','head_y','free_y'])or v['flag']['source_stem']['direction']!=v['stem']['direction']):return False
    for stream in p['source_streams']:
        for a in stream['attacks']:
            all_attacks.append(a)
            if bool(a['heads'])==bool(a['rest']):return False
            if F(a['duration'])!=VALUES[a['type']]*(F(3,2)if a['dots']else 1):return False
            members=[lookup[h]for h in a['heads']]
            if any((r['value']['type'],r['value']['dots'])!=(a['type'],a['dots'])for r in members):return False
            if len(members)>1:
                stems=[r['value']['stem']for r in members]
                if any(s is None for s in stems):return False
                if any(s['direction']!=stems[0]['direction']or abs(s['x']-stems[0]['x'])>=.18*u or abs(s['free_y']-stems[0]['free_y'])>=.2*u for s in stems):return False
    if any(abs(a['column_x']-b['column_x'])<.65*u and a['onset']!=b['onset']for a in all_attacks for b in all_attacks):return False
    return True

def floating_events(root):
    """Protect existing directions/harmony at absolute symbolic positions."""
    events=[];division=1
    for mi,m in enumerate(root.findall('part/measure'),1):
        cursor=F(0)
        for c in m:
            if c.tag=='attributes':
                if c.findtext('divisions'):division=int(c.findtext('divisions'))
            elif c.tag in ['backup','forward']:cursor+=F(int(c.findtext('duration')),division)*(-1 if c.tag=='backup'else 1)
            elif c.tag=='note':
                if c.find('chord')is None and c.find('grace')is None:cursor+=F(int(c.findtext('duration','0')),division)
            elif c.tag not in ['print','barline']:
                node=copy.deepcopy(c);offset=node.find('offset');onset=cursor+(F(offset.text)/division if offset is not None else 0)
                if offset is not None:node.remove(offset)
                events.append((mi,str(onset),semantic(node)))
    return sorted(events,key=str)
def apply(plan,candidate,target):
    candidate,target=Path(candidate),Path(target);assert candidate.resolve()!=target.resolve()
    if not plan.get('proposals'):target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[],'review':plan.get('review',[]),'reference_used':False}
    for s in plan['source_inputs']:assert sha(s['path'])==s['sha256'],'Source inputs changed'
    if sha(candidate)!=plan['candidate_sha256']:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'candidate_changed_or_already_applied'}]}
    verified=replan(**{k:Path(v)for k,v in plan['inference_inputs'].items()},candidate=candidate)
    if verified!=plan:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'plan_differs_from_actual_source_replay'}],'reference_used':False}
    root=ET.parse(candidate).getroot();old=read(root);rests=rest_events(root);events_before=analyze(candidate)[1];accepted=[];withheld=[]
    for p in plan['proposals']:
        mi=p['measure'];rr=p['source_rows'];current=[i for i,n in enumerate(old)if n['measure']==mi];valid=True;lookup={r['id']:r for r in rr};graces=p['preserved_graces'];grace_ordinals={g['ordinal']for g in graces}
        if len(grace_ordinals)!=len(graces)or grace_ordinals!={i for i in current if old[i]['grace']}:valid=False
        for g in graces:
            n=old[g['ordinal']];anchor=lookup.get(g['anchor_id']);proof=g['source_grace_proof']
            if any(g['source_note'][k]!=n[k]for k in FIELDS)or not n['grace']or not proof['accepted']or not proof['reduced_body_and_flag_independently_proved']or proof['written_type']!=n['node'].findtext('type')or anchor is None or(anchor['staff'],anchor['voice'],anchor['onset'])!=(n['staff'],n['voice'],n['onset']):valid=False
        current=[i for i in current if i not in grace_ordinals]
        bound=[r for r in rr if r['ordinal']is not None]
        if not p['existing_model_note_count_retained']or not p['all_physical_heads_and_stem_chords_complete']or len(lookup)!=len(rr)or {r['ordinal']for r in bound}!=set(current)or len({r['ordinal']for r in bound})!=len(bound)or {r['id']for r in rr if r['ordinal']is None}!=set(p['missing_ids']):valid=False
        try:valid=valid and source_consistent(p)
        except (KeyError,ValueError,TypeError,IndexError):valid=False
        if not valid:withheld.append({'measure':mi,'reason':'source_inventory_membership_or_value_conflict'});continue
        for r in rr:
            n=old[r['ordinal']]if r['ordinal']is not None else None;v=r['value'];shape=r['shape_proof']
            if(n is not None and any(r['source_note'][k]!=n[k]for k in FIELDS))or F(r['duration'])!=VALUES[v['type']]*(F(3,2)if v['dots']else 1)or not valid_pitch(r,p):valid=False;break
            if shape['kind']!=('half'if v['type']=='half'else'whole'if v['type']=='whole'else'filled')or shape['iou']<=.7 or shape['kind_margin']<=.12:valid=False;break
            if v['type']=='whole'and v['stem']is not None or v['type']!='whole'and v['stem']is None:valid=False;break
            if v.get('flag')and not v['flag']['accepted']:valid=False;break
            if n is not None and r['new_pitch']!=[n[k]for k in ['step','alter','octave']]and(n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None):valid=False;break
        attacked=[];restindices=[]
        for stream in p['source_streams']:
            cursor=F(stream['attacks'][0]['onset'])
            if cursor<0:valid=False
            for a in stream['attacks']:
                if F(a['onset'])!=cursor or a['voice']!=stream['voice']:valid=False
                cursor+=F(a['duration']);attacked.extend(a['heads'])
                for hid in a['heads']:
                    r=lookup[hid]
                    if(r['onset'],r['duration'],r['voice'],r['staff'])!=(a['onset'],a['duration'],a['voice'],a['staff']):valid=False
                if a['rest']:
                    b=a['binding'];index=b['current_rest_index'];restindices.append(index)
                    if not b['proof']['accepted']or index is None or b['source_model_rest']!={k:rests[mi][index][k]for k in REST_FIELDS}:valid=False
            if cursor!=F(stream['end'])or cursor>F(p['bar_length']):valid=False
        if collections.Counter(attacked)!=collections.Counter(lookup.keys())or sorted(restindices)!=list(range(len(rests[mi]))):valid=False
        if len({s['voice']for s in p['source_streams']})!=len(p['source_streams']):valid=False
        if any(F(m['numerator']*4,m['denominator'])!=F(p['bar_length'])for m in p['source_meters']):valid=False
        times=[t for m in root.findall('part/measure')[:mi]for t in m.findall('attributes/time')]
        if not times or any(t.find('senza-misura')is not None or t.findtext('beats')is None or not t.findtext('beats').isdigit()or F(int(t.findtext('beats'))*4,int(t.findtext('beat-type')))!=F(p['bar_length'])for t in times[-1:]):valid=False
        # No unsourced change to the printed meter or mid-measure attributes.
        measure=root.findall('part/measure')[mi-1];seen=False
        for child in measure:
            if child.tag in['note','backup','forward']:
                seen=True
                if child.tag in ['backup','forward']and(child.attrib or any(q.tag not in ['duration','voice','staff']or q.attrib or len(q)for q in child)):valid=False
            elif child.tag=='attributes'and seen and any(q.tag!='divisions'for q in child):valid=False
        try:marks=beam_marks(p)
        except ValueError as e:valid=False;withheld.append({'measure':mi,'reason':str(e)})
        if not valid:withheld.append({'measure':mi,'reason':'source_identity_value_clock_or_content_conflict'});continue
        accepted.append((p,marks))
    if not accepted:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':withheld,'reference_used':False}
    grid=math.lcm(*(int(n.text)for n in root.findall('part/measure/attributes/divisions')),*[F(r['duration']).denominator for p,_ in accepted for r in p['source_rows']]);original_nodes={id(n['node']):i for i,n in enumerate(old)};division=1;bymeasure={p['measure']:(p,marks)for p,marks in accepted};changes=[]
    for mi,m in enumerate(root.findall('part/measure'),1):
        if mi not in bymeasure:
            for d in m.findall('attributes/divisions'):division=int(d.text)
            continue
        p,marks=bymeasure[mi];lookup={r['id']:r for r in p['source_rows']};cursor=F(0);prefix=[];extras=[];tail=[]
        for order,c in enumerate(list(m)):
            node=copy.deepcopy(c)
            if c.tag=='attributes':
                if c.findtext('divisions'):division=int(c.findtext('divisions'));node.find('divisions').text=str(grid)
                prefix.append(node);continue
            if c.tag in['backup','forward']:cursor+=F(int(c.findtext('duration')),division)*(-1 if c.tag=='backup'else 1);continue
            if c.tag=='note':
                if c.find('chord')is None and c.find('grace')is None:cursor+=F(int(c.findtext('duration','0')),division)
                continue
            if c.tag=='barline':tail.append(node);continue
            if c.tag=='print'and cursor==0:prefix.append(node);continue
            if c.findtext('offset')is not None:node.find('offset').text=str(int(F(c.findtext('offset'))*grid/division))
            if node.tag in ['direction','harmony']:
                absolute=cursor+(F(node.findtext('offset','0'))/grid)
                offset=node.find('offset')
                if offset is None and absolute:offset=ET.SubElement(node,'offset')
                if offset is not None:offset.text=str(int(absolute*grid))
                extras.append({'onset':F(0),'order':order,'node':node,'staff':node.findtext('staff','1')})
            else:extras.append({'onset':cursor,'order':order,'node':node,'staff':node.findtext('staff','1')})
        attr=ET.Element('attributes');ET.SubElement(attr,'divisions').text=str(grid);prefix.insert(0,attr);streams=[]
        for stream in sorted(p['source_streams'],key=lambda s:(int(s['voice'])if s['voice'].isdigit()else 999,s['voice'])):
            items=[]
            for a in stream['attacks']:
                if a['rest']:
                    n=copy.deepcopy(rests[mi][a['binding']['current_rest_index']]['node']);nodes=[n]
                else:
                    members=sorted([lookup[h]for h in a['heads']],key=lambda r:(r['octave']*7+'CDEFGAB'.index(r['step']),r['id']));nodes=[]
                    for j,r in enumerate(members):
                        n=copy.deepcopy(old[r['ordinal']]['node'])if r['ordinal']is not None else ET.Element('note')
                        if r['ordinal']is None:
                            pitch=ET.SubElement(n,'pitch');ET.SubElement(pitch,'step');ET.SubElement(pitch,'octave');ET.SubElement(n,'staff').text=r['staff']
                        else:n.find('staff').text=r['staff']
                        for tag in['chord','duration','voice','type','dot','time-modification','beam','stem']:
                            for q in n.findall(tag):n.remove(q)
                        if j:ET.SubElement(n,'chord')
                        if r['source_note']is None or r['new_pitch']!=[r['source_note'][k]for k in ['step','alter','octave']]:
                            pitch=n.find('pitch');step,alter,octave=r['new_pitch'];pitch.find('step').text=step;pitch.find('octave').text=str(octave);aa=pitch.find('alter')
                            if aa is None:aa=ET.SubElement(pitch,'alter')
                            aa.text=str(alter)
                            for accidental in n.findall('accidental'):n.remove(accidental)
                            sign=r['pitch_proof'].get('explicit_source_sign')
                            if sign:ET.SubElement(n,'accidental').text={-2:'flat-flat',-1:'flat',0:'natural',1:'sharp',2:'double-sharp'}[alter]
                        for level,text in marks.get(r['id'],{}).items():ET.SubElement(n,'beam',number=str(level)).text=text
                        if r['value']['stem']is not None:ET.SubElement(n,'stem').text='up'if r['value']['up']else'down'
                        nodes.append(n)
                for n in nodes:
                    for tag in['duration','voice','type','dot']:
                        for q in n.findall(tag):n.remove(q)
                    ET.SubElement(n,'duration').text=str(int(F(a['duration'])*grid));ET.SubElement(n,'voice').text=stream['voice'];ET.SubElement(n,'type').text=a['type']
                    for _ in range(a['dots']):ET.SubElement(n,'dot')
                before=[copy.deepcopy(old[g['ordinal']]['node'])for g in p['preserved_graces']if g['anchor_id']in a['heads']]
                nodes=before+nodes
                items.append({'onset':F(a['onset']),'order':a['id'],'nodes':nodes,'duration':F(a['duration']),'staff':a['staff']})
            streams.append({'voice':stream['voice'],'staff':stream['staff'],'items':items})
        for e in extras:
            options=[s for s in streams if s['staff']==e['staff']];chosen=next((s for s in streams if s['voice']==e['node'].findtext('voice')),None)or(options[0]if options else streams[0]);chosen['items'].append(e)
        children=prefix;cursor=F(0)
        def jump(onset,voice,staff):
            nonlocal cursor
            if cursor!=onset:
                move=ET.Element('forward'if onset>cursor else'backup');ET.SubElement(move,'duration').text=str(int(abs(onset-cursor)*grid))
                if onset>cursor:ET.SubElement(move,'voice').text=voice;ET.SubElement(move,'staff').text=staff
                children.append(move);cursor=onset
        for s in streams:
            jump(F(0),s['voice'],s['staff'])
            for e in sorted(s['items'],key=lambda e:(e['onset'],e['order'])):
                jump(e['onset'],s['voice'],s['staff'])
                if 'nodes'in e:children.extend(e['nodes']);cursor+=e['duration']
                else:children.append(e['node'])
        jump(F(p['bar_length']),streams[-1]['voice'],streams[-1]['staff']);children.extend(tail)
        if grid!=division:reset=ET.Element('attributes');ET.SubElement(reset,'divisions').text=str(division);children.append(reset)
        m[:]=children;changes.append({'measure':mi,'retained_pitched_notes':sum(r['ordinal']is not None for r in p['source_rows']),'added_source_heads':p['missing_ids'],'source_complete_streams':len(p['source_streams']),'pitch_changes':[{'ordinal':r['ordinal'],'old':[r['source_note'][k]for k in ['step','alter','octave']],'new':r['new_pitch']}for r in p['source_rows']if r['source_note']is not None and r['new_pitch']!=[r['source_note'][k]for k in ['step','alter','octave']]],'clock_changes':[r['ordinal']for r in p['source_rows']if r['source_note']is not None and any(r[k]!=r['source_note'][k]for k in ['staff','voice','onset','duration'])]})
    final_target=target;target=target.with_suffix('.pending.musicxml');raw=final_target.with_suffix('.raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True);normalize(raw,target);newroot=ET.parse(target).getroot();new=read(newroot);added=[(p,r)for p,_ in accepted for r in p['source_rows']if r['ordinal']is None];assert len(new)==len(old)+len(added);changed={r['ordinal']:r for p,_ in accepted for r in p['source_rows']if r['ordinal']is not None};newby=collections.defaultdict(list)
    for n in new:newby[tuple(n[k]for k in FIELDS if k!='chord')].append(n)
    for i,n in enumerate(old):
        expected={k:n[k]for k in FIELDS};r=changed.get(i)
        if r:expected.update(staff=r['staff'],onset=r['onset'],duration=r['duration'],voice=r['voice'],step=r['new_pitch'][0],alter=r['new_pitch'][1],octave=r['new_pitch'][2])
        matches=newby[tuple(expected[k]for k in FIELDS if k!='chord')];assert len(matches)==1,(i,expected)
        if r:assert protected(n['node'],r['new_pitch']!=[n[k]for k in ['step','alter','octave']])==protected(matches[0]['node'],r['new_pitch']!=[n[k]for k in ['step','alter','octave']]),'Protected retained note expression changed'
        else:assert semantic(n['node'])==semantic(matches[0]['node']),'Unrelated pitched note changed'
    for p,r in added:
        expected={'part':1,'measure':p['measure'],'staff':r['staff'],'voice':r['voice'],'onset':r['onset'],'duration':r['duration'],'step':r['new_pitch'][0],'alter':r['new_pitch'][1],'octave':r['new_pitch'][2],'grace':False};matches=newby[tuple(expected[k]for k in FIELDS if k!='chord')];assert len(matches)==1;node=matches[0]['node'];assert not node.attrib and not any(c.tag in ['notations','tie','lyric','play']for c in node),'Invented expression or identity on added note'
    changed_measures=set(bymeasure);events_after=analyze(target)[1];assert[e for e in events_before if e['measure_index']not in changed_measures]==[e for e in events_after if e['measure_index']not in changed_measures]
    newrests=rest_events(newroot)
    for p,_ in accepted:
        mi=p['measure'];expected=[]
        for stream in p['source_streams']:
            for a in stream['attacks']:
                if not a['rest']:continue
                n=rests[mi][a['binding']['current_rest_index']];identity={k:n[k]for k in REST_FIELDS};identity.update(voice=stream['voice'],onset=a['onset'],duration=a['duration'],type=a['type'],dots=a['dots']);expected.append((identity,protected(n['node'])))
        actual=[({k:n[k]for k in REST_FIELDS},protected(n['node']))for n in newrests[mi]]
        assert sorted(expected,key=str)==sorted(actual,key=str),'Retained rest identity or protected content changed'
    assert floating_events(ET.parse(candidate).getroot())==floating_events(newroot),'Existing direction/harmony symbolic position changed'
    target.replace(final_target)
    return {'changes':changes,'withheld':withheld,'reference_used':False,'all_existing_pitched_notes_retained':True,'added_pitched_notes':len(added),'all_existing_note_expression_children_preserved':True,'all_retained_rest_content_preserved':True,'all_existing_directions_at_original_symbolic_positions':True,'source_expression_placement_certified':False,'all_other_measure_events_preserved':True,'candidate_sha256':sha(final_target)}
