"""Conservative MusicXML zero-event boundary repair, independent of answers.

No pitch, rhythm, source title, target count or reference file is consulted.
Transactions preserve all note/rest events modulo removed zero-event measures.
"""
import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
class Conflict(Exception):pass
def canonical(e):
    e=copy.deepcopy(e)
    for n in e.iter():n.text=n.text.strip()if n.text and n.text.strip()else None;n.tail=None
    return ET.tostring(e,encoding='unicode')
def merge_barline(measure,node,location):
    existing=next((b for b in measure.findall('barline')if b.get('location','right')==location),None)
    if existing is None:
        existing=ET.SubElement(measure,'barline',location=location)
    for child in node:
        same=existing.findall(child.tag)
        if any(canonical(c)==canonical(child)for c in same):continue
        if same:raise Conflict('conflicting_boundary_'+child.tag)
        existing.append(copy.deepcopy(child))
    order={'bar-style':0,'footnote':1,'level':2,'wavy-line':3,'segno':4,'coda':5,'fermata':6,'ending':7,'repeat':8}
    existing[:]=sorted(existing,key=lambda c:order.get(c.tag,999))
    return existing
def known_initial_header(measures,index,known_homr):
    """Recognize an untimed initial header separated by homr repeatStart.

    Never shift divisions/time in an arbitrary interior or incomplete empty
    measure. A full initial header, actual following notes and the exact
    known homr forward-repeat boundary are all required.
    """
    if not known_homr or index!=0 or len(measures)<2:return False
    first,next_measure=measures[:2]
    if not list(first)or any(c.tag not in ['attributes','print']for c in first):return False
    if any(k!='number'for k in first.attrib):return False
    if not next_measure.findall('note'):return False
    forward=[b for b in next_measure.findall('barline')if b.find('repeat')is not None and b.find('repeat').get('direction')=='forward']
    if len(forward)!=1 or len(forward[0])!=1:return False
    allowed={'divisions','key','time','staves','part-symbol','clef'}
    nodes=[n for a in first.findall('attributes')for n in a]
    keys=[(n.tag,n.get('number',''))for n in nodes]
    if not nodes or any(n.tag not in allowed for n in nodes)or len(set(keys))!=len(keys):return False
    tags={n.tag for n in nodes}
    if not {'divisions','time','staves','clef'}<=tags:return False
    try:
        divisions=int(first.findtext('attributes/divisions'));staves=int(first.findtext('attributes/staves'))
        if divisions<=0 or staves<=0:return False
    except (ValueError,TypeError):return False
    original={k:canonical(n)for k,n in zip(keys,nodes)}
    following=[n for a in next_measure.findall('attributes')for n in a]
    if any((n.tag,n.get('number',''))in original and canonical(n)!=original[n.tag,n.get('number','')]for n in following):return False
    return True

def repair_tree(original,*,homr_forward_repeat_convention=False):
    root=copy.deepcopy(original);changes=[];withheld=[];maps={}
    for pi,part in enumerate(root.findall('part'),1):
        measures=part.findall('measure');initial={id(m):i for i,m in enumerate(measures,1)}
        i=0
        while i<len(measures):
            m=measures[i];children=list(m)
            if not children or any(c.tag not in ['barline','print','attributes']for c in children):i+=1;continue
            if any(k!='number'for k in m.attrib)or any(c.tag=='barline'and any(k!='location'for k in c.attrib)for c in children):i+=1;continue
            # Absence of notes is insufficient: only print and key/clef changes
            # have an unambiguous next-measure boundary interpretation here.
            initial_header=known_initial_header(measures,i,homr_forward_repeat_convention)
            if not initial_header and any(c.tag=='attributes'and(any(n.tag not in ['key','clef']for n in c)or not len(c))for c in children):
                withheld.append({'part':pi,'measure':initial[id(m)],'reason':'unsupported_empty_measure_context'});i+=1;continue
            prev=measures[i-1]if i else None;following=measures[i+1]if i+1<len(measures)else None
            targets=[];reason=None
            for c in children:
                if c.tag in ['print','attributes']:
                    if following is None:reason='terminal_context_has_no_following_measure';break
                    targets.append(('next_context',c,following));continue
                location=c.get('location','right')
                if location=='right' and all(n.tag=='ending'and n.get('type')in ['stop','discontinue']for n in c)and len(c):
                    if prev is None:reason='terminal_ending_has_no_previous_measure';break
                    targets.append(('previous_boundary',c,prev))
                elif location=='left'and all((n.tag=='repeat'and n.get('direction')=='forward')or(n.tag=='ending'and n.get('type')=='start')for n in c)and len(c):
                    if following is None:reason='start_boundary_has_no_following_measure';break
                    targets.append(('next_boundary',c,following))
                else:reason='empty_measure_boundary_semantics_ambiguous';break
            if reason:withheld.append({'part':pi,'measure':initial[id(m)],'reason':reason});i+=1;continue
            # Merge into detached copies before committing a transaction.
            copies={id(target):copy.deepcopy(target)for _,_,target in targets}
            try:
                prepend=[]
                for kind,c,target in targets:
                    if kind=='previous_boundary':merge_barline(copies[id(target)],c,'right')
                    elif kind=='next_boundary':merge_barline(copies[id(target)],c,'left')
                    else:prepend.append((target,copy.deepcopy(c)))
                for target,c in reversed(prepend):copies[id(target)].insert(0,c)
            except Conflict as e:withheld.append({'part':pi,'measure':initial[id(m)],'reason':str(e)});i+=1;continue
            for _,_,target in targets:
                target[:]=list(copies[id(target)])
            part.remove(m);measures.pop(i)
            changes.append({'part':pi,'original_measure':initial[id(m)],'operation':'remove_proven_zero_event_boundary_container','transfers':[{'kind':k,'to_original_measure':initial[id(t)]}for k,_,t in targets]})
        # Forward repeats belong to the left edge even when the decoder put
        # them in a right barline. Never move a combined/ambiguous boundary.
        for m in measures if homr_forward_repeat_convention else []:
            if not any(c.tag in ['note','forward','backup']for c in m):continue
            for b in list(m.findall('barline')):
                if b.get('location','right')!='right' or b.find('repeat')is None or b.find('repeat').get('direction')!='forward':continue
                if len(b)!=1:withheld.append({'part':pi,'measure':initial[id(m)],'reason':'mixed_forward_repeat_boundary'});continue
                trial=copy.deepcopy(m)
                try:merge_barline(trial,b,'left')
                except Conflict as e:withheld.append({'part':pi,'measure':initial[id(m)],'reason':str(e)});continue
                m.remove(b);merge_barline(m,b,'left')
                changes.append({'part':pi,'original_measure':initial[id(m)],'operation':'forward_repeat_at_left_edge'})
        maps[pi]={initial[id(m)]:j for j,m in enumerate(measures,1)}
        if any(c['part']==pi and c['operation']=='remove_proven_zero_event_boundary_container'for c in changes):
            for j,m in enumerate(measures,1):m.set('number',str(j))
    return root,{'changes':changes,'withheld':withheld,'measure_maps':maps}
def apply(source,target,*,homr_forward_repeat_convention=False):
    source,target=Path(source),Path(target);before=source.read_bytes();digest=hashlib.sha256(before).hexdigest()
    original=ET.fromstring(before);result,audit=repair_tree(original,homr_forward_repeat_convention=homr_forward_repeat_convention)
    if not audit['changes']:target.write_bytes(before)
    else:ET.ElementTree(result).write(target,encoding='utf-8',xml_declaration=True)
    old=analyze(source)[1];new=analyze(target)[1];mapping=audit['measure_maps']
    adjusted=[]
    for event in old:
        pi=event['part']
        assert event['measure_index']in mapping[pi], 'Never remove a timed event container'
        mapped=mapping[pi][event['measure_index']]
        label=result.findall('part')[pi-1].findall('measure')[mapped-1].get('number')
        adjusted.append({**event,'measure_index':mapped,'measure_label':label})
    assert adjusted==new,'All source note/rest event fields must be preserved'
    assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
    audit.update(source_sha256=digest,candidate_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),all_note_rest_events_preserved_modulo_proven_empty_measure_map=True,homr_forward_repeat_convention_explicitly_enabled=homr_forward_repeat_convention,reference_used=False,whole_score_accuracy_claimed=False)
    return audit
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--homr-forward-repeat-convention',action='store_true');a=ap.parse_args();assert a.input.resolve()!=a.out.resolve();assert not a.out.exists();r=apply(a.input,a.out,homr_forward_repeat_convention=a.homr_forward_repeat_convention);a.out.with_suffix('.audit.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
