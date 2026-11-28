"""Apply a source-complete counterstem schedule without adding/deleting notes."""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm'),str(ROOT.parent/'optimal-omr/scripts')]
from source_temporal_notes import read as read_notes,clef_events
from source_paired_export import source_beam_marks
from source_counterstem_partition import VALUES
from normalize_musicxml import normalize
from xml_events import analyze
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']
def semantic(node):
    node=copy.deepcopy(node)
    for c in node.iter():
        if c.text is not None and not c.text.strip():c.text=None
        if c.tail is not None and not c.tail.strip():c.tail=None
    return ET.tostring(node)

def marks_for(proposal):
    marks=source_beam_marks(proposal);rows={r['ordinal']:r for r in proposal['source_rows']}
    for h in proposal['source_hooks']:
        i=h['ordinal'];proof=h['proof'];r=rows[i];level=proof['level']
        if not proof['accepted']or proof['mark']not in ['backward hook','forward hook']or not proof['actual_stem_contact_without_gap_fill']or proof['head_id']!=r['head_id']or r['value']['beam_level']!=level or level in marks[i]or marks[i].get(1)not in ['begin','end']:raise ValueError('source_hook_conflicts_with_rail_or_value')
        marks[i][level]=proof['mark']
    for r in rows.values():
        if r['value']['beam_level']and not r['value'].get('flag')and set(marks[r['ordinal']])!=set(range(1,r['value']['beam_level']+1)):raise ValueError('source_beam_level_coverage_incomplete')
    return marks

def apply(plan,candidate,target):
    candidate,target=Path(candidate),Path(target);assert candidate.resolve()!=target.resolve();root=ET.parse(candidate).getroot();before=analyze(candidate)[1];oldnotes=read_notes(root);changes=[];withheld=[];accepted=[]
    for s in plan['source_inputs']:assert sha(s['path'])==s['sha256'],'Source inputs changed'
    if sha(candidate)!=plan['candidate_sha256']:
        target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'candidate_bytes_changed_or_already_applied'}],'reference_used':False}
    divisions={int(n.text)for n in root.findall('part/measure/attributes/divisions')}
    if len(divisions)!=1:
        target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'multiple_divisions_require_separate_source_proof'}],'reference_used':False}
    grid=next(iter(divisions))
    for p in plan['proposals']:
        mi=p['measure'];m=root.findall('part/measure')[mi-1];notes=[(i,n)for i,n in enumerate(oldnotes)if n['measure']==mi];rows=p['source_rows'];valid=True
        if len(rows)!=len(notes)or{r['ordinal']for r in rows}!={i for i,n in notes}or len({r['head_id']for r in rows})!=len(rows):withheld.append({'measure':mi,'reason':'incomplete_one_to_one_source_inventory'});continue
        for r in rows:
            n=oldnotes[r['ordinal']];old=r['source_note'];v=r['value']
            if old!={k:n[k]for k in old}or r['source_type']!=n['node'].findtext('type')or r['source_dots']!=len(n['node'].findall('dot'))or r['staff']!=n['staff']:valid=False;break
            if F(r['duration'])!=VALUES[v['type']]*(F(3,2)if v['dots']else 1)or(F(r['duration'])*grid).denominator!=1:valid=False;break
            step,alter,octave=r['new_pitch']
            if r['geometry']['index']!=octave*7+'CDEFGAB'.index(step):valid=False;break
            if[step,alter,octave]!=[old['step'],old['alter'],old['octave']]:
                proof=r.get('pitch_proof')
                if proof is None or not proof['same_staff_octave_carry_history']or n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None:valid=False;break
                if any(q.get('excluded_all_supported_source_signs',{}).get('accepted')is not True for q in proof['same_staff_octave_carry_history']if 'sign'not in q):valid=False;break
        if not valid:withheld.append({'measure':mi,'reason':'note_value_pitch_or_source_identity_unproved'});continue
        streams=collections.defaultdict(list)
        for r in rows:streams[r['role']].append(r)
        for role,rr in streams.items():
            cursor=F(0)
            for r in sorted(rr,key=lambda r:r['x']):
                if F(r['onset'])!=cursor:valid=False;break
                cursor+=F(r['duration'])
            if cursor!=F(p['source_bar_length']):valid=False
        if not valid or set(streams)!={0,1,2}:withheld.append({'measure':mi,'reason':'incomplete_independent_source_clocks'});continue
        mid=[c for j,c in enumerate(m)if c.tag=='attributes'and any(t.tag in ['note','backup','forward']for t in list(m)[:j])]
        if collections.Counter(map(semantic,mid))!=collections.Counter(semantic(ET.fromstring(c['xml']))for c in p['source_clef_events']):withheld.append({'measure':mi,'reason':'source_clef_inventory_changed'});continue
        try:marks=marks_for(p)
        except ValueError as e:withheld.append({'measure':mi,'reason':str(e)});continue
        accepted.append((p,marks))
    unchanged={i:copy.deepcopy(m)for i,m in enumerate(root.findall('part/measure'),1)if i not in {p['measure']for p,_ in accepted}}
    if not accepted:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':withheld,'reference_used':False}
    for p,marks in accepted:
        mi=p['measure'];m=root.findall('part/measure')[mi-1];timeline=[]
        for r in p['source_rows']:
            n=copy.deepcopy(oldnotes[r['ordinal']]['node']);old=r['source_note'];step,alter,octave=r['new_pitch']
            for tag in ['chord','duration','voice','type','dot','beam','stem']:
                for c in n.findall(tag):n.remove(c)
            pitch=n.find('pitch');pitch.find('step').text=step;pitch.find('octave').text=str(octave);aa=pitch.find('alter')
            if aa is None:aa=ET.SubElement(pitch,'alter')
            aa.text=str(alter)
            if[step,alter,octave]!=[old['step'],old['alter'],old['octave']]:
                for a in n.findall('accidental'):n.remove(a)
            if r.get('explicit_source_accidental')is not None:
                for a in n.findall('accidental'):n.remove(a)
                ET.SubElement(n,'accidental').text={-2:'flat-flat',-1:'flat',0:'natural',1:'sharp',2:'double-sharp'}[r['explicit_source_accidental']['alter']]
            ET.SubElement(n,'duration').text=str(int(F(r['duration'])*grid));ET.SubElement(n,'voice').text=str(r['role']+1);ET.SubElement(n,'type').text=r['value']['type']
            for _ in range(r['value']['dots']):ET.SubElement(n,'dot')
            ET.SubElement(n,'stem').text='up'if r['value']['up']else'down'
            for level,text in sorted(marks[r['ordinal']].items()):ET.SubElement(n,'beam',number=str(level)).text=text
            timeline.append((r['role'],F(r['onset']),1,r['x'],n))
        for j,c in enumerate(p['source_clef_events']):timeline.append((0,F(c['onset']),0,j,ET.fromstring(c['xml'])))
        children=[c for j,c in enumerate(m)if c.tag=='print'or c.tag=='attributes'and not any(q.tag in ['note','backup','forward']for q in list(m)[:j])];tail=[c for c in m if c.tag=='barline'];cursor=F(0)
        for role,onset,kind,x,node in sorted(timeline,key=lambda r:r[:4]):
            if onset!=cursor:
                move=ET.Element('backup'if onset<cursor else'forward');ET.SubElement(move,'duration').text=str(int(abs(cursor-onset)*grid));children.append(move);cursor=onset
            children.append(node)
            if kind:cursor+=F(int(node.findtext('duration')),grid)
        assert cursor==F(p['source_bar_length']);m[:]=children+tail;changes.append({'measure':mi,'retained_pitched_notes':len(p['source_rows']),'changed_clock_or_value_ordinals':p['changed_clock_or_value_ordinals'],'changed_pitch_ordinals':p['changed_pitch_ordinals'],'source_roles':3,'source_hooks':p['source_hooks'],'source_clef_onsets':[c['onset']for c in p['source_clef_events']]})
    raw=target.with_suffix('.raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True);normalize(raw,target);tree=ET.parse(target);part=tree.getroot().find('part');mm=part.findall('measure')
    for mi,saved in unchanged.items():
        i=list(part).index(mm[mi-1]);part.remove(mm[mi-1]);part.insert(i,saved)
    tree.write(target,encoding='utf-8',xml_declaration=True);after=analyze(target)[1];newnotes=read_notes(tree.getroot());assert len(oldnotes)==len(newnotes)and len(before)==len(after)
    for p,marks in accepted:
        for r in p['source_rows']:
            new=[n for n in newnotes if n['measure']==p['measure']and n['staff']==r['staff']and n['voice']==str(r['role']+1)and n['onset']==r['onset']and[n['step'],n['alter'],n['octave']]==r['new_pitch']]
            assert len(new)==1 and new[0]['duration']==r['duration']
            protected=lambda n:collections.Counter(semantic(c)for c in n if c.tag not in ['pitch','duration','voice','type','dot','beam','stem','accidental'])
            assert protected(oldnotes[r['ordinal']]['node'])==protected(new[0]['node']),'Retained expression changed'
    changed={p['measure']for p,_ in accepted};assert[e for e in before if e['measure_index']not in changed]==[e for e in after if e['measure_index']not in changed]
    return {'changes':changes,'withheld':withheld,'retained_note_count':len(newnotes),'no_pitched_notes_added_or_deleted':True,'surviving_expression_children_preserved':True,'other_measure_events_preserved':True,'reference_used':False,'candidate_sha256':sha(target)}
