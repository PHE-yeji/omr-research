"""Guarded reconstruction from complete source inventory with explicit deltas."""
import collections,copy,hashlib,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import read_notes
from xml_events import analyze
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord','clef']
ORDER={t:i for i,t in enumerate(['grace','cue','chord','pitch','unpitched','rest','duration','tie','instrument','footnote','level','voice','type','dot','accidental','time-modification','stem','notehead','notehead-text','staff','beam','notations','lyric','play','listen'])}
def signature(n):return tuple(n[k]for k in FIELDS)+(n['node'].findtext('type'),len(n['node'].findall('dot')),ET.tostring(n['node'].find('time-modification'))if n['node'].find('time-modification')is not None else None)
def apply(plan,candidate,target):
    candidate,target=Path(candidate),Path(target);assert candidate.resolve()!=target.resolve();root=ET.parse(candidate).getroot();primary=ET.parse(plan['primary']).getroot();baseline=read_notes(primary);current=read_notes(root);before=analyze(candidate)[1];accepted=[];withheld=[];changes=[]
    for p in plan['proposals']:
        for r in p['source_inputs']:assert sha(r['path'])==r['sha256'],'Source inputs changed'
        mi=p['measure'];a=[(i,n)for i,n in enumerate(baseline)if n['measure']==mi];b=[n for n in current if n['measure']==mi]
        if len(a)!=len(b)or collections.Counter(signature(n)for i,n in a)!=collections.Counter(signature(n)for n in b)or any([signature(n)for i,n in a if n['voice']==v]!=[signature(n)for n in b if n['voice']==v]for v in {n['voice']for i,n in a}):
            withheld.append({'measure':mi,'reason':'current_note_inventory_or_order_changed'});continue
        oldm=primary.findall('part/measure')[mi-1];m=root.findall('part/measure')[mi-1]
        if oldm.find('note/rest')is not None or m.find('note/rest')is not None or any(c.tag not in ['attributes','print','note','backup','forward','barline']for c in m):withheld.append({'measure':mi,'reason':'new_rest_or_context_attachment'});continue
        removed=set(p['removed_note_ordinals']);kept=[r['baseline_ordinal']for r in p['source_rows']if r['baseline_ordinal']is not None]
        assert len(kept)==len(set(kept))and set(kept)|removed=={i for i,n in a}and not set(kept)&removed
        assert len({r['head_id']for r in p['source_rows']})==len(p['source_rows'])
        bins=collections.defaultdict(list)
        for n in b:bins[signature(n)].append(n['node'])
        bindings={i:copy.deepcopy(bins[signature(n)].pop(0))for i,n in a}
        if any(any(c.tag not in ['pitch','duration','voice','type','dot','stem','staff','beam','notations']for c in bindings[i])or any(len(q)for q in bindings[i].findall('notations'))for i in removed):
            withheld.append({'measure':mi,'reason':'surplus_note_has_protected_content'});continue
        # All surviving pitch spellings and expression nodes come from their
        # exact current source-provenance note. Only clocks/types change.
        valid=True
        for r in p['source_rows']:
            i=r['baseline_ordinal']
            if i is not None and(r['step'],r['alter'],r['octave'],r['staff'])!=tuple(baseline[i][k]for k in ['step','alter','octave','staff']):valid=False;break
        if not valid:withheld.append({'measure':mi,'reason':'existing_pitch_change_not_authorized'});continue
        accepted.append((p,bindings))
    if not accepted:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':withheld,'reference_used':False}
    grids=[int(n.text)for n in root.findall('part/measure/attributes/divisions')];grid=math.lcm(*grids,*(F(r[k]).denominator for p,_ in accepted for r in p['source_rows']for k in ['onset','duration']))
    assert len(set(grids))==1 and grid==grids[0],'Separate scaling transaction required to preserve unrelated XML'
    changed={p['measure']for p,_ in accepted};unaffected={mi:ET.tostring(m)for mi,m in enumerate(root.findall('part/measure'),1)if mi not in changed};expressions=[]
    expected=[e for e in before if e['measure_index']not in changed]
    for p,bindings in accepted:
        mi=p['measure'];m=root.findall('part/measure')[mi-1];marks=collections.defaultdict(dict);streams=collections.defaultdict(list)
        for beam in p['source_rails']:
            members=sorted([r for r in p['source_rows']if r['ordinal']in beam['ordinals']],key=lambda r:r['x'])
            assert len({r['role']for r in members})==1
            for level in range(1,beam['stack']['count']+1):
                for j,r in enumerate(members):marks[r['head_id']][level]='begin'if j==0 else'end'if j==len(members)-1 else'continue'
        for r in p['source_rows']:
            i=r['baseline_ordinal'];node=copy.deepcopy(bindings[i])if i is not None else ET.Element('note')
            if i is None:
                pitch=ET.SubElement(node,'pitch');ET.SubElement(pitch,'step').text=r['step'];ET.SubElement(pitch,'alter').text=str(r['alter']);ET.SubElement(pitch,'octave').text=str(r['octave'])
            else:expressions.append((mi,r['head_id'],[ET.tostring(c)for c in node if c.tag not in ['duration','voice','type','dot','stem','staff','beam','accidental']]))
            for tag in ['duration','voice','type','dot','stem','staff','beam']:
                for child in node.findall(tag):node.remove(child)
            ET.SubElement(node,'duration').text=str(int(F(r['duration'])*grid));ET.SubElement(node,'voice').text=str(r['role']+1);ET.SubElement(node,'type').text=r['type']
            for _ in range(r['dots']):ET.SubElement(node,'dot')
            ET.SubElement(node,'stem').text='up'if r['value']['up']else'down';ET.SubElement(node,'staff').text=r['staff']
            for level,text in sorted(marks[r['head_id']].items()):ET.SubElement(node,'beam',number=str(level)).text=text
            node[:]=sorted(node,key=lambda c:ORDER.get(c.tag,999));streams[r['role']].append((r,node))
        children=[c for c in m if c.tag in ['attributes','print']];tail=[c for c in m if c.tag=='barline'];cursor=F(0)
        for role,rows in sorted(streams.items()):
            if cursor:b=ET.Element('backup');ET.SubElement(b,'duration').text=str(int(cursor*grid));children.append(b)
            cursor=F(0)
            for r,node in sorted(rows,key=lambda q:q[0]['x']):assert F(r['onset'])==cursor;children.append(node);cursor+=F(r['duration'])
            assert str(cursor)==p['source_bar_length']
        m[:]=children+tail
        for r in p['source_rows']:
            base=next((e for j,e in enumerate([e for e in analyze(Path(plan['primary']))[1]if not e['rest']])if j==r['baseline_ordinal']),None)if r['baseline_ordinal']is not None else None
            e=copy.deepcopy(base or next(e for e in before if e['measure_index']==mi and not e['rest']));e.update(part=1,measure_index=mi,measure_label=m.get('number'),staff=r['staff'],voice=str(r['role']+1),onset=r['onset'],duration=r['duration'],step=r['step'],alter=str(r['alter']),octave=str(r['octave']),type=r['type'],dots=r['dots'],grace=False,chord=False,rest=False,actual_notes=None,normal_notes=None)
            if r['baseline_ordinal']is None:e['accidental']=None
            else:e['accidental']=bindings[r['baseline_ordinal']].findtext('accidental')
            expected.append(e)
        changes.append({'measure':mi,'source_notes':len(p['source_rows']),'removed_baseline_ordinals':p['removed_note_ordinals'],'added_source_heads':[r['head_id']for r in p['source_rows']if r['baseline_ordinal']is None],'complete_independent_lengths':p['complete_stream_lengths']})
    assert all(ET.tostring(m)==unaffected[mi]for mi,m in enumerate(root.findall('part/measure'),1)if mi in unaffected)
    for p,bindings in accepted:
        m=root.findall('part/measure')[p['measure']-1];sortedrows=[r for role in sorted({r['role']for r in p['source_rows']})for r in sorted([q for q in p['source_rows']if q['role']==role],key=lambda q:q['x'])]
        byhead={r['head_id']:node for r,node in zip(sortedrows,m.findall('note'))}
        for mi,h,old in expressions:
            if mi!=p['measure']:continue
            new=[ET.tostring(c)for c in byhead[h]if c.tag not in ['duration','voice','type','dot','stem','staff','beam','accidental']];assert collections.Counter(new)==collections.Counter(old),'Surviving note expressions changed'
    ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True);after=analyze(target)[1];fields=sorted(before[0]);count=lambda ee:collections.Counter(tuple(e[k]for k in fields)for e in ee)
    if count(after)!=count(expected):
        target.with_suffix('.inventory-failure.json').write_text(json.dumps({'missing':[dict(zip(fields,k))for k in(count(expected)-count(after)).elements()],'extra':[dict(zip(fields,k))for k in(count(after)-count(expected)).elements()]},indent=2))
        raise AssertionError('Export differs from exact independently proved field changes')
    return {'changes':changes,'withheld':withheld,'surviving_pitch_and_expression_children_preserved':True,'unaffected_measures_xml_preserved':True,'reference_used':False,'candidate_sha256':sha(target)}
