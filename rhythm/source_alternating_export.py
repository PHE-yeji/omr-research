"""Apply a complete physical-role clock while preserving source note content."""
import collections,copy,hashlib,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import read_notes
from normalize_musicxml import normalize
from xml_events import analyze
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']
def apply(plan,candidate,target):
    candidate,target=Path(candidate),Path(target);assert candidate.resolve()!=target.resolve();root=ET.parse(candidate).getroot();primary=ET.parse(plan['primary']).getroot();baseline=read_notes(primary);current=read_notes(root);before=analyze(candidate)[1];changes=[];withheld=[];accepted=[]
    for proposal in plan['proposals']:
        for r in proposal['source_inputs']:assert sha(r['path'])==r['sha256'],'Source inputs changed'
        mi=proposal['measure'];a=[(i,n)for i,n in enumerate(baseline)if n['measure']==mi];b=[n for n in current if n['measure']==mi]
        signature=lambda n:tuple(n[k]for k in FIELDS)+(n['node'].findtext('type'),len(n['node'].findall('dot')),ET.tostring(n['node'].find('time-modification'),encoding='unicode')if n['node'].find('time-modification')is not None else None)
        voices={n['voice']for i,n in a}
        if len(a)!=len(b)or collections.Counter(signature(n)for i,n in a)!=collections.Counter(signature(n)for n in b)or any([signature(n)for i,n in a if n['voice']==voice]!=[signature(n)for n in b if n['voice']==voice]for voice in voices):
            withheld.append({'measure':mi,'reason':'current_note_order_or_identity_changed'});continue
        if {i for i,n in a}!={r['ordinal']for r in proposal['source_rows']}:
            withheld.append({'measure':mi,'reason':'incomplete_note_inventory'});continue
        if any(r['source_note']!={k:baseline[r['ordinal']][k]for k in r['source_note']}for r in proposal['source_rows']):raise AssertionError('Plan note identities changed')
        # This exporter repairs scheduling only. New value-reading proposals
        # must use a separately tested transaction rather than silently alter
        # a previously exported duration/type/dot identity here.
        if any((r['duration'],r['type'],r['dots'])!=(baseline[r['ordinal']]['duration'],baseline[r['ordinal']]['node'].findtext('type'),len(baseline[r['ordinal']]['node'].findall('dot')))for r in proposal['source_rows']):
            withheld.append({'measure':mi,'reason':'source_value_change_requires_separate_exporter'});continue
        oldm=primary.findall('part/measure')[mi-1];newm=root.findall('part/measure')[mi-1]
        restfields=['staff','voice','onset','duration','type','dots','grace','actual_notes','normal_notes']
        expectedrests=collections.Counter(tuple(e[k]for k in restfields)for e in analyze(Path(plan['primary']))[1]if e['measure_index']==mi and e['rest'])
        actualrests=collections.Counter(tuple(e[k]for k in restfields)for e in before if e['measure_index']==mi and e['rest'])
        if expectedrests!=actualrests:
            withheld.append({'measure':mi,'reason':'rest_inventory_changed'});continue
        arests=[n for n in oldm.findall('note')if n.find('rest')is not None];brests=[n for n in newm.findall('note')if n.find('rest')is not None]
        if len(arests)!=len(brests)or len(arests)!=len(proposal['source_rests']):
            withheld.append({'measure':mi,'reason':'rest_count_changed'});continue
        by_signature=collections.defaultdict(list)
        for n in b:by_signature[signature(n)].append(n['node'])
        bindings={i:copy.deepcopy(by_signature[signature(n)].pop(0))for i,n in a};restbindings={};used=set();valid=True
        for rr in proposal['source_rests']:
            options=[i for i,n in enumerate(brests)if i not in used and n.findtext('staff','1')==rr['staff']and n.findtext('type')==rr['type']]
            if len(options)!=1:valid=False;break
            i=options[0];used.add(i);restbindings[rr['token_index']]=copy.deepcopy(brests[i])
        if not valid:withheld.append({'measure':mi,'reason':'rest_identity_not_unique'});continue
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
        for group in p['source_rails']:
            members=[r for r in p['source_rows']if r['ordinal']in group['ordinals']];members.sort(key=lambda r:r['x'])
            for level in range(1,group['stack']['count']+1):
                for j,r in enumerate(members):marks[r['ordinal']][level]='begin'if j==0 else'end'if j==len(members)-1 else'continue'
        for r in p['source_rows']+p['source_rests']:
            node=copy.deepcopy(restbindings[r['token_index']]if r.get('rest')else bindings[r['ordinal']])
            for tag in ['chord','duration','voice','beam','stem']:
                for n in node.findall(tag):node.remove(n)
            ET.SubElement(node,'duration').text=str(int(F(r['duration'])*grid));ET.SubElement(node,'voice').text=str(r['role']+1)
            if not r.get('rest'):
                ET.SubElement(node,'stem').text='up'if r['value']['up']else'down'
                for level,text in sorted(marks[r['ordinal']].items()):ET.SubElement(node,'beam',number=str(level)).text=text
            streams[r['role']].append((F(r['onset']),r['x'],node,r))
        prefix=[c for c in m if c.tag not in ['note','backup','forward','barline']];tail=[c for c in m if c.tag=='barline'];children=prefix;last=F(0)
        for role,rows in sorted(streams.items()):
            if last:
                backup=ET.Element('backup');ET.SubElement(backup,'duration').text=str(int(last*grid));children.append(backup)
            last=F(0)
            for onset,x,node,r in sorted(rows,key=lambda v:(v[0],v[1])):
                assert onset==last;children.append(node);last+=F(r['duration'])
            assert last==F(p['source_bar_length'])
        m[:]=children+tail;changes.append({'measure':mi,'notes':len(p['source_rows']),'rests':len(p['source_rests']),'independently_proved_length':p['source_bar_length'],'source_roles':3,'note_onset_changes':len(p['changed_note_ordinals'])})
    raw=target.with_suffix('.raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True);normalize(raw,target)
    normalized=ET.parse(target);part=normalized.getroot().find('part');mm=part.findall('measure')
    for mi,saved in unchanged_measures.items():
        index=list(part).index(mm[mi-1]);part.remove(mm[mi-1]);part.insert(index,saved)
    normalized.write(target,encoding='utf-8',xml_declaration=True)
    after=analyze(target)[1];ignore={'onset','voice','chord','accidental'}
    keys=sorted(set(before[0])-ignore);counter=lambda ee:collections.Counter(tuple(e[k]for k in keys)for e in ee)
    assert counter(before)==counter(after),'All pitch, count, value, rest and staff identities must remain'
    changed={p['measure']for p,_,_ in accepted};assert [r for r in before if r['measure_index']not in changed]==[r for r in after if r['measure_index']not in changed]
    return {'changes':changes,'withheld':withheld,'note_count_pitch_duration_type_dots_staff_preserved':True,'unrelated_measures_events_preserved':True,'reference_used':False,'candidate_sha256':sha(target)}
if __name__=='__main__':
    OUT=ROOT/'round36';p=json.loads((OUT/'alternating-plan.json').read_text());candidate=ROOT/'round34/unseen-new-work/first-inference/page-01/source.candidate.musicxml';target=OUT/'page1-alternating-development.musicxml';r=apply(p,candidate,target);(OUT/'alternating-export-audit.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
