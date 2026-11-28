"""Delete only a complete-source-proved surplus role; preserve all other events."""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import read_notes
from xml_events import analyze
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord','clef']
def signature(n):
    return tuple(n[k]for k in FIELDS)+(n['node'].findtext('type'),len(n['node'].findall('dot')),ET.tostring(n['node'].find('time-modification'),encoding='unicode')if n['node'].find('time-modification')is not None else None)
def disposable(node):
    return not any(c.tag not in {'chord','pitch','duration','voice','type','dot','stem','staff','beam','notations'}for c in node)and not any(len(c)for c in node.findall('notations'))
def apply(plan,candidate,target):
    candidate,target=Path(candidate),Path(target)
    assert candidate.resolve()!=target.resolve()
    root=ET.parse(candidate).getroot();primary=ET.parse(plan['primary']).getroot();baseline=read_notes(primary);current=read_notes(root);before=analyze(candidate)[1];changes=[];withheld=[];deleted=[];pending=[]
    for p in plan['proposals']:
        for r in p['source_inputs']:assert sha(r['path'])==r['sha256'],'Source inputs changed'
        mi=p['measure'];a=[(i,n)for i,n in enumerate(baseline)if n['measure']==mi];b=[n for n in current if n['measure']==mi]
        if len(a)!=len(b)or collections.Counter(signature(n)for i,n in a)!=collections.Counter(signature(n)for n in b)or any([signature(n)for i,n in a if n['voice']==voice]!=[signature(n)for n in b if n['voice']==voice]for voice in {n['voice']for i,n in a}):
            withheld.append({'measure':mi,'reason':'current_note_inventory_or_order_changed'});continue
        afields=['staff','voice','onset','duration','type','dots','grace','actual_notes','normal_notes']
        restsig=lambda e:tuple(e[k]for k in afields)
        oldrests=[restsig(e)for e in analyze(Path(plan['primary']))[1]if e['measure_index']==mi and e['rest']];newrests=[restsig(e)for e in before if e['measure_index']==mi and e['rest']]
        if oldrests!=newrests:
            withheld.append({'measure':mi,'reason':'current_rest_inventory_changed'});continue
        removed=set(p['removed_note_ordinals']);retained={r['baseline_ordinal']for r in p['source_rows']}
        assert retained|removed=={i for i,n in a}and not retained&removed
        assert len(p['source_rows'])==len(retained)and all(not r['new_source_role']for r in p['source_rows'])
        assert removed=={r['removed_ordinal']for r in p['contests']}
        assert all(r['retained_ordinal']in retained for r in p['contests'])
        assert len(set(p['complete_stream_lengths']))==1 and p['source_bar_length']==p['complete_stream_lengths'][0]
        bins=collections.defaultdict(list)
        for n in b:bins[signature(n)].append(n['node'])
        bindings={i:bins[signature(n)].pop(0)for i,n in a};m=root.findall('part/measure')[mi-1]
        valid=True;transactions=[]
        for i in sorted(removed):
            node=bindings[i];index=list(m).index(node)
            if not disposable(node):valid=False;break
            # A pitched anchor followed by a chord requires a separate
            # reconstruction proof. Do not silently detach the chord.
            if node.find('chord')is None and index+1<len(m)and m[index+1].tag=='note'and m[index+1].find('chord')is not None:valid=False;break
            replacement=None
            if node.find('chord')is None:
                replacement=ET.Element('forward')
                for tag in ['duration','voice','staff']:
                    if node.find(tag)is not None:replacement.append(copy.deepcopy(node.find(tag)))
            transactions.append((node,replacement,index,i))
        if not valid:
            withheld.append({'measure':mi,'reason':'protected_extra_annotation_or_chord_anchor'});continue
        pending.append((mi,m,transactions))
    if not pending:
        target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':withheld,'reference_used':False}
    unchanged={mi:ET.tostring(m)for mi,m in enumerate(root.findall('part/measure'),1)if mi not in {i for i,_,_ in pending}}
    surviving_nodes={id(n['node']):ET.tostring(n['node'])for n in current if n['node']not in [node for _,_,tx in pending for node,_,_,_ in tx]}
    pitched_events=[e for e in before if not e['rest']]
    for mi,m,transactions in pending:
        for node,replacement,index,i in reversed(transactions):
            current_index=list(m).index(node);assert current_index==index
            event_index=next(j for j,n in enumerate(current)if n['node']is node)
            deleted.append(pitched_events[event_index]);m.remove(node)
            if replacement is not None:m.insert(index,replacement)
        changes.append({'measure':mi,'removed_extra_roles':len(transactions),'other_note_clocks_unchanged':True})
    assert all(ET.tostring(m)==unchanged[mi]for mi,m in enumerate(root.findall('part/measure'),1)if mi in unchanged)
    assert all(ET.tostring(n)==surviving_nodes[id(n)]for n in root.findall('part/measure/note')if id(n)in surviving_nodes)
    ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
    fields=sorted(before[0]);count=lambda ee:collections.Counter(tuple(e[k]for k in fields)for e in ee)
    assert count(analyze(target)[1])==count(before)-count(deleted),'Other event fields changed'
    return {'changes':changes,'withheld':withheld,'removed_events':deleted,'all_surviving_pitched_note_nodes_identical':True,'all_other_event_fields_identical':True,'all_unaffected_measures_identical':True,'reference_used':False,'candidate_sha256':sha(target)}
