"""Serialize exact MusicXML events in complete logical-voice streams.

Interleaved short/long groups can import differently in score applications.
Canonical per-voice streams preserve every original symbolic onset, duration,
pitch and staff, with explicit voice/staff on gap forwards.
"""
import collections,copy,hashlib,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from normalize_musicxml import normalize
from xml_events import analyze

def canonicalize(source,output):
    _,before=analyze(source);root=ET.parse(source).getroot();measure_audits=[]
    for pi,part in enumerate(root.findall('part'),1):
        divisions=[int(d.text)for d in part.findall('measure/attributes/divisions')];grid=math.lcm(*(divisions or[1]));division=1
        for mi,measure in enumerate(part.findall('measure'),1):
            cursor=Fraction(0);last=Fraction(0);last_group=None;streams=collections.defaultdict(list);extras=[];prefix=[];tail=[];max_end=Fraction(0)
            for order,child in enumerate(list(measure)):
                if child.tag in['backup','forward']:
                    cursor+=Fraction(int(child.findtext('duration','0')),division)*(-1 if child.tag=='backup'else 1);continue
                node=copy.deepcopy(child)
                if child.tag=='attributes':
                    if child.findtext('divisions'):division=int(child.findtext('divisions'));node.find('divisions').text=str(grid)
                    if cursor==0:prefix.append(node)
                    else:extras.append({'onset':cursor,'order':order,'node':node,'staff':next((c.get('number','1')for c in node.findall('clef')),'1')})
                    continue
                if child.tag=='note':
                    chord=child.find('chord')is not None;grace=child.find('grace')is not None
                    onset=last if chord else cursor
                    if not chord:last=onset
                    duration=Fraction(int(child.findtext('duration','0')),division);voice=child.findtext('voice','1');staff=child.findtext('staff','1')
                    if node.find('duration')is not None:
                        value=duration*grid;assert value.denominator==1;node.find('duration').text=str(int(value))
                    if chord:
                        if last_group is None or last_group['onset']!=onset or last_group['voice']!=voice:raise ValueError('Cross-voice chord cannot be canonicalized without resolving its identity')
                        last_group['nodes'].append(node)
                    else:
                        last_group={'onset':onset,'duration':Fraction(0)if grace else duration,'order':order,'nodes':[node],'voice':voice,'staff':staff}
                        streams[voice].append(last_group)
                    max_end=max(max_end,onset+duration)
                    if not chord and not grace:cursor+=duration
                    continue
                if node.tag=='barline':tail.append(node);continue
                if node.tag=='print'and cursor==0:prefix.append(node);continue
                offset=node.find('offset')
                if offset is not None and offset.text is not None:
                    value=Fraction(offset.text)*grid/division;assert value.denominator==1;offset.text=str(int(value))
                extras.append({'onset':cursor,'order':order,'node':node,'staff':node.findtext('staff','1')})
            if not streams:continue
            if mi==1 and not any(n.find('divisions')is not None for n in prefix if n.tag=='attributes'):
                aa=ET.Element('attributes');ET.SubElement(aa,'divisions').text=str(grid);prefix.insert(0,aa)
            voice_sort=lambda v:(int(v)if v.isdigit()else 999,v)
            voices=sorted(streams,key=voice_sort)
            for e in extras:
                explicit=e['node'].findtext('voice')
                options=[v for v in voices if any(item['staff']==e['staff']for item in streams[v])]
                voice=explicit if explicit in streams else(options[0]if options else voices[0])
                streams[voice].append(e)
            children=list(prefix);previous_cursor=Fraction(0)
            def jump(current,wanted,voice,staff):
                difference=wanted-current
                if difference:
                    movement=ET.Element('forward'if difference>0 else'backup');value=abs(difference)*grid;assert value.denominator==1
                    ET.SubElement(movement,'duration').text=str(int(value))
                    if difference>0:ET.SubElement(movement,'voice').text=voice;ET.SubElement(movement,'staff').text=staff
                    children.append(movement)
                return wanted
            for index,voice in enumerate(voices):
                if index:jump(previous_cursor,Fraction(0),voice,streams[voice][0]['staff'])
                current=Fraction(0)
                for item in sorted(streams[voice],key=lambda e:(e['onset'],e['order'])):
                    current=jump(current,item['onset'],voice,item['staff'])
                    if 'nodes'in item:children.extend(item['nodes']);current+=item['duration']
                    else:children.append(item['node'])
                previous_cursor=current
            if tail:jump(previous_cursor,max_end,voices[-1],streams[voices[-1]][0]['staff'])
            children.extend(tail);measure[:]=children
            measure_audits.append({'part':pi,'measure':mi,'logical_voices':voices,'endpoint_quarters':str(max_end),'divisions':grid})
    raw=Path(output).with_suffix('.voice-streams-raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True)
    normalize(raw,output);raw.unlink();_,after=analyze(output)
    def event_multiset(events):
        return collections.Counter(tuple((k,str(v))for k,v in e.items()if k!='accidental')for e in events)
    assert event_multiset(before)==event_multiset(after),'Canonical serialization changed a symbolic musical event'
    result={'source':str(source),'output':str(output),'measures':measure_audits,'exact_symbolic_event_multiset_preserved':True,
       'note_count_preserved':len(before)==len(after),'reference_used':False,'independent_import_timing_verified':False,
       'candidate_sha256':hashlib.sha256(Path(output).read_bytes()).hexdigest()}
    Path(output).with_suffix('.voice-streams-audit.json').write_text(json.dumps(result,indent=2));return result
