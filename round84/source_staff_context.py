"""Preserve source staff definitions for parts that enter after the first system.

Only a source-absent, note-free opening is eligible. The first actual source
staff must supply a confident clef reading and an actual detected clef glyph.
Definitions are seeded before rendering; absent staves remain hidden and their
silent time is explicit. Existing source notes/clefs/lyrics are not rewritten.
No work names, page numbers, manual transcriptions or expected counts are inputs.
"""
import copy
from fractions import Fraction as F
import xml.etree.ElementTree as ET

from copisteria import write


def presence(reading, plans):
    layout=reading.layout
    places=write._align_systems(reading,plans)
    columns=[(i,c)for i,sy in enumerate(layout.systems)
             for c in range(1+max((max(v)for v in sy.columns if v),default=-1))]
    result=[]
    for plan in plans:
        measures=[]
        for system,column in columns:
            sy=layout.systems[system];staffs=[]
            for position in plan.staves:
                staff=places[system].get(position)
                bars=[]if staff is None else[j for j,c in enumerate(sy.columns[sy.staves.index(staff)])if c==column]
                staffs.append(None if not bars else dict(source_staff=staff,source_bar=bars[0],system=system,column=column))
            measures.append(staffs)
        result.append(measures)
    return result


def _timing(root):
    """Each actual written column's span; preserve upbeats and local bar lengths."""
    spans={};divisions={};contexts={}
    for p,part in enumerate(root.findall('part')):
        div=F(1);key=None;time=None
        for i,m in enumerate(part.findall('measure')):
            cursor=F(0);onset=F(0);extent=F(0)
            for el in m:
                if el.tag=='attributes':
                    if el.find('divisions')is not None:div=F(el.findtext('divisions'))
                    if el.find('key')is not None:key=el.find('key')
                    if el.find('time')is not None:time=el.find('time')
                elif el.tag in ['forward','backup']:
                    cursor+=F(el.findtext('duration','0'))/div*(1 if el.tag=='forward'else -1)
                    extent=max(extent,cursor)
                elif el.tag=='note'and el.find('grace')is None:
                    if el.find('chord')is None:onset=cursor
                    duration=F(el.findtext('duration','0'))/div
                    extent=max(extent,onset+duration)
                    if el.find('chord')is None:cursor+=duration
            divisions[p,i]=div
            spans[i]=max(spans.get(i,F(0)),extent)
            if i not in contexts and (key is not None or time is not None):contexts[i]=(key,time)
    return spans,divisions,contexts


def _attributes(measure):
    attrs=measure.find('attributes')
    if attrs is None:
        attrs=ET.Element('attributes');measure.insert(0,attrs)
    return attrs


def _clef_key(node):
    return tuple(node.findtext(k)for k in ['sign','line','clef-octave-change'])


def _context_key(node):
    if node is None:return None
    return (node.tag,tuple((e.tag,(e.text or '').strip())for e in node.iter()if not list(e)))


def _insert_context(attrs,tag,node):
    copied=copy.deepcopy(node)
    if tag=='time':copied.set('print-object','no')
    following=['staves','part-symbol','instruments','clef','staff-details','transpose','for-part','directive','measure-style']
    if tag=='key':following=['time']+following
    insert=next((i for i,e in enumerate(attrs)if e.tag in following),len(attrs))
    attrs.insert(insert,copied)


def _proof(reading,entry,clef):
    staff=reading.layout.staves[entry['source_staff']]
    token_id=staff.bars[entry['source_bar']]
    token=reading.tok[token_id].get('clef')
    if not token or token.get('p',0)<.95:return None
    name=token['v'];sign,line,octave=write.CLEF_XML.get(name,(None,None,None))
    if (sign,str(line)if line else None,str(octave)if octave else None)!=_clef_key(clef):return None
    glyphs=[]
    for s in reading.layout.syms:
        if s.staff!=entry['source_staff']or s.box[0]>staff.x0+6*staff.sp:continue
        rd=reading.tok.get(s.i,{})
        if rd.get('cls',{}).get('v')=='clef_'+name and rd.get('cls',{}).get('p',0)>=.9 and rd.get('real',{}).get('p',0)>=.9:
            glyphs.append(dict(symbol=s.i,box=list(s.box),reading=rd))
    if len(glyphs)!=1:return None
    return dict(**entry,bar_token=token_id,clef_reading=token,actual_glyph=glyphs[0])


def repair(root, reading):
    """Return a separate tree; old sealed exports are never overwritten."""
    result=copy.deepcopy(root);changes=[]
    plans=write._plan_parts(reading);source=presence(reading,plans)
    parts=result.findall('part')
    if len(parts)!=len(plans):raise ValueError('Part identity differs from owning source writer')
    spans,divisions,contexts=_timing(result)
    for pi,(part,plan,rows)in enumerate(zip(parts,plans,source)):
        ms=part.findall('measure')
        if len(ms)!=len(rows):raise ValueError('Measure columns differ from owning source writer')
        # The part must be entirely absent before entry; partial grand-staff
        # absence needs its own per-staff timing treatment.
        entry=next((i for i,row in enumerate(rows)if any(s is not None for s in row)),None)
        if entry is None or entry==0:continue
        initial=ms[0].findall('attributes/clef')
        if initial:continue
        if any(m.find('note')is not None or m.find('forward')is not None or m.find('backup')is not None for m in ms[:entry]):
            raise ValueError('A supposedly absent source part has existing timed content')
        if any(s is None for s in rows[entry]):continue
        evidence=[];clefs=[]
        for staff_no,at in enumerate(rows[entry],1):
            clef=next((c for c in ms[entry].findall('attributes/clef')if int(c.get('number','1'))==staff_no),None)
            proof=None if clef is None else _proof(reading,at,clef)
            if proof is None:break
            evidence.append(proof);clefs.append(clef)
        if len(clefs)!=len(plan.staves):continue
        lengths=[spans.get(i,F(0))*divisions[pi,i]for i in range(entry)]
        if any(d<=0 or d.denominator!=1 for d in lengths):continue
        attrs=_attributes(ms[0]);key,time=contexts.get(0,(None,None))
        # These definitions describe a silent hidden staff, not printed music.
        # The original first-appearance definitions are retained unchanged.
        for tag,node in [('key',key),('time',time)]:
            if node is not None and attrs.find(tag)is None:
                _insert_context(attrs,tag,node)
        for clef in clefs:attrs.append(copy.deepcopy(clef))
        last_context={'key':_context_key(key),'time':_context_key(time)}
        for index,m in enumerate(ms[1:entry],1):
            key,time=contexts.get(index,(None,None))
            for tag,node in [('key',key),('time',time)]:
                current=_context_key(node)
                if node is not None and current!=last_context[tag]:
                    _insert_context(_attributes(m),tag,node)
                    last_context[tag]=current
        for target,show in [(ms[0],False),(ms[entry],True)]:
            at=_attributes(target)
            for staff_no in range(1,len(plan.staves)+1):
                kwargs={'print-object':'yes'if show else'no'}
                if len(plan.staves)>1:kwargs['number']=str(staff_no)
                details=ET.SubElement(at,'staff-details',kwargs)
                ET.SubElement(details,'staff-lines').text='5'
        for m,length in zip(ms[:entry],lengths):
            fwd=ET.SubElement(m,'forward');ET.SubElement(fwd,'duration').text=str(length.numerator)
        changes.append(dict(part=part.get('id'),first_source_measure=entry+1,
                            source_evidence=evidence,initial_silent_measures=entry,
                            added_silent_durations=[str(d/divisions[pi,i])for i,d in enumerate(lengths)],
                            existing_notes_unchanged=True,reference_used=False))
    if changes:
        # Preserve the actual source boundaries: an absent introduction must
        # not be reflowed together with the later visible vocal staff.
        first_part=parts[0].findall('measure');offset=0
        for i,system in enumerate(reading.layout.systems):
            if i and offset<len(first_part):
                measure=first_part[offset];pr=measure.find('print')
                if pr is None:pr=ET.Element('print');measure.insert(0,pr)
                pr.set('new-system','yes')
            offset+=1+max((max(c)for c in system.columns if c),default=-1)
    return result,changes
