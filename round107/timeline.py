"""Exact local MusicXML timing transactions; no pitches or model probabilities change."""
import copy
from fractions import Fraction as F
from math import lcm
from xml.etree import ElementTree as E


def canonical(node):
    return node.tag,tuple(sorted(node.attrib.items())),(node.text or '').strip(),tuple(canonical(c)for c in node)


def static_note(node):
    node=copy.deepcopy(node)
    for tag in ['duration','time-modification']:
        for c in node.findall(tag):node.remove(c)
    n=node.find('notations')
    if n is not None:
        for c in n.findall('tuplet'):n.remove(c)
        if not len(n):node.remove(n)
    return canonical(node)


def read_measure(measure,division):
    cursor=F(0);last=F(0);notes=[];children=[]
    for child in measure:
        before=cursor
        if child.tag=='attributes'and child.findtext('divisions')is not None:
            division=F(child.findtext('divisions'))
        elif child.tag in ['forward','backup']:
            cursor+=F(child.findtext('duration'))/division*(1 if child.tag=='forward'else-1)
        elif child.tag=='note':
            chord=child.find('chord')is not None
            if not chord:last=cursor
            duration=F(child.findtext('duration','0'))/division
            notes.append(dict(node=child,onset=str(last),duration=str(duration),division=division,
                              chord=chord,voice=child.findtext('voice','1'),staff=child.findtext('staff','1')))
            if not chord:cursor+=duration
        children.append(dict(node=child,before=before,division=division))
    return dict(notes=notes,children=children,division=division,end=cursor)


def score_rows(root):
    rows={}
    for pi,part in enumerate(root.findall('part'),1):
        division=F(1)
        for mi,measure in enumerate(part.findall('measure'),1):
            row=read_measure(measure,division);division=row['division'];rows[(pi,mi)]=row
    return rows


def validate_group(row,plan):
    aa=plan['attacks'];notes=row['notes']
    if len(aa)!=3 or any(not a for a in aa):raise ValueError('Require three complete physical attacks')
    flat=[i for a in aa for i in a]
    if len(set(flat))!=len(flat)or min(flat)<0 or max(flat)>=len(notes):raise ValueError('Nonunique note ownership')
    if F(plan['written_duration'])!=F(1,4):raise ValueError('This transaction requires source double-beam sixteenths')
    locations={(notes[i]['voice'],notes[i]['staff'])for i in flat}
    if len(locations)!=1:raise ValueError('A source group must occupy one staff and voice')
    for a in aa:
        if a!=list(range(a[0],a[-1]+1))or notes[a[0]]['chord']:raise ValueError('Invalid chord root/order')
        if any(not notes[i]['chord']for i in a[1:]):raise ValueError('Incomplete shared chord membership')
        if a[-1]+1<len(notes)and notes[a[-1]+1]['chord']:raise ValueError('A chord member was omitted')
        for i in a:
            n=notes[i]['node']
            if n.find('pitch')is None or n.find('grace')is not None or n.findall('dot')or n.findtext('type')!='16th':
                raise ValueError('Source attack is not an ordinary undotted filled sixteenth')
            ratio=n.find('time-modification')
            if ratio is not None and(ratio.findtext('actual-notes'),ratio.findtext('normal-notes'))!=('3','2'):
                raise ValueError('Do not replace another or nested tuplet')
            marks=n.findall('notations/tuplet')
            if len(marks)>1 or any(t.get('number','1')!='1'for t in marks):
                raise ValueError('Do not erase separately numbered or nested tuplet notation')


def mark_tuplet(node,boundary):
    for c in node.findall('time-modification'):node.remove(c)
    tm=E.Element('time-modification');E.SubElement(tm,'actual-notes').text='3';E.SubElement(tm,'normal-notes').text='2'
    at=next((i for i,c in enumerate(node)if c.tag in ['stem','notehead','notehead-text','staff','beam','notations','lyric','play','listen']),len(node))
    node.insert(at,tm)
    notation=node.find('notations')
    if notation is not None:
        for c in notation.findall('tuplet'):notation.remove(c)
    if boundary:
        if notation is None:
            notation=E.Element('notations');at=next((i for i,c in enumerate(node)if c.tag in ['lyric','play','listen']),len(node));node.insert(at,notation)
        E.SubElement(notation,'tuplet',type=boundary,number='1')
    elif notation is not None and not len(notation):node.remove(notation)


def rewrite(xml,plans):
    if not plans:return xml,dict(changed_notes=[])
    root=E.fromstring(xml);before=score_rows(copy.deepcopy(root));targets={};factors={}
    for plan in plans:
        key=(plan['part'],plan['measure']);row=before[key];validate_group(row,plan)
        duration=F(1,6);start=F(plan['start'])
        for attack_index,attack in enumerate(plan['attacks']):
            for member_index,i in enumerate(attack):
                if(key,i)in targets:raise ValueError('Overlapping source transactions')
                boundary='start'if attack_index==0 else'stop'if attack_index==2 else None
                targets[(key,i)]=dict(onset=start+attack_index*duration,duration=duration,
                    boundary=boundary if member_index==0 else None)
                div=row['notes'][i]['division'];factor=lcm((duration*div).denominator,((start+attack_index*duration)*div).denominator)
                factors[key[0]]=lcm(factors.get(key[0],1),factor)
    changed=[]
    for(key,i),target in targets.items():
        old=before[key]['notes'][i]
        if(F(old['onset']),F(old['duration']))!=(target['onset'],target['duration']):
            changed.append(dict(part=key[0],measure=key[1],note_index=i,old_onset=old['onset'],old_duration=old['duration'],
                                onset=str(target['onset']),duration=str(target['duration'])))
    if not changed:return xml,dict(changed_notes=[])
    for pi in factors:
        for node in root.findall('part')[pi-1].iter():
            if node.tag in ['divisions','duration','offset']and node.text:
                factors[pi]=lcm(factors[pi],F(node.text).denominator)
    for pi,factor in factors.items():
        if factor==1:continue
        for node in root.findall('part')[pi-1].iter():
            if node.tag in ['divisions','duration','offset']and node.text:node.text=str(F(node.text)*factor)
    current=score_rows(root)
    for key in sorted({k for k,_ in targets}):
        measure=root.findall('part')[key[0]-1].findall('measure')[key[1]-1];row=current[key]
        children=[];cursor=F(0);last=F(0);index=0
        def move(at,division):
            nonlocal cursor
            if at!=cursor:
                ticks=abs(at-cursor)*division
                if ticks.denominator!=1:raise ValueError('Timing cannot be represented exactly')
                motion=E.Element('forward'if at>cursor else'backup');E.SubElement(motion,'duration').text=str(ticks.numerator)
                children.append(motion);cursor=at
        for record in row['children']:
            child=record['node'];division=record['division']
            if child.tag in ['forward','backup']:continue
            if child.tag!='note':
                move(record['before'],division);children.append(child);continue
            old=row['notes'][index];target=targets.get((key,index));index+=1
            at=target['onset']if target else F(old['onset']);duration=target['duration']if target else F(old['duration'])
            if old['chord']:
                if at!=last:raise ValueError('An unselected chord would lose its root')
            else:move(at,division);last=at
            if target:
                ticks=duration*division
                if ticks.denominator!=1:raise ValueError('Nonintegral duration')
                child.find('duration').text=str(ticks.numerator);mark_tuplet(child,target['boundary'])
            children.append(child)
            if not old['chord']:cursor+=duration
        move(row['end'],row['division']);measure[:]=children
    after=score_rows(root)
    for key,prior in before.items():
        found=after[key]['notes']
        if len(prior['notes'])!=len(found):raise ValueError('A note was added or removed')
        for i,(a,b)in enumerate(zip(prior['notes'],found)):
            if static_note(a['node'])!=static_note(b['node']):raise ValueError('Non-rhythm note content changed')
            target=targets.get((key,i));wanted=(str(target['onset']),str(target['duration']))if target else(a['onset'],a['duration'])
            if(b['onset'],b['duration'])!=wanted:raise ValueError('An unselected event moved')
            if not target:
                marks=lambda n:[canonical(c)for path in ['time-modification','notations/tuplet']for c in n.findall(path)]
                if marks(a['node'])!=marks(b['node']):raise ValueError('Unselected tuplet notation changed')
        def context(rows):
            result=[]
            for record in rows['children']:
                node=copy.deepcopy(record['node'])
                if node.tag in ['note','forward','backup']:continue
                for division in node.findall('divisions'):node.remove(division)
                for offset in node.iter('offset'):
                    if offset.text:offset.text=str(F(offset.text)/record['division'])
                result.append((canonical(node),record['before']))
            return result
        if context(prior)!=context(after[key]):raise ValueError('Non-note musical context moved or changed')
    return E.tostring(root,encoding='utf-8',xml_declaration=True),dict(changed_notes=changed,
        all_note_identities_and_non_rhythm_content_preserved=True,all_unselected_events_preserved=True)
