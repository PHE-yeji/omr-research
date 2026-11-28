"""Write source-ordered beam voices that move between physical staves.

Written cue values remain free-cadenza placeholders. Companion voices retain
baseline onsets and chord membership; no fixed performance clock is inferred.
"""
import collections
import xml.etree.ElementTree as ET
from fractions import Fraction
from preserved_staff import scale_time


def add(parent,tag,text=None,**attrs):
    child=ET.SubElement(parent,tag,attrs)
    if text is not None:child.text=str(text)
    return child


def emit(measure,attributes,graph,mi,division,scale):
    attacks=[a for a in graph['attacks']if a['measure']==mi]
    extras=[e for e in graph['extra_events']if e['token']['measure']==mi]
    bybeam=collections.defaultdict(list);streams=collections.defaultdict(list)
    for a in attacks:
        bybeam[a['beam_id']].append(a)
        streams[a['logical_voice']].append({'kind':'attack','data':a,'order':(a['system_index'],a['x'])})
    for group in bybeam.values():group.sort(key=lambda a:a['x'])
    voices_with_attacks=set(streams)
    chords={}
    for e in extras:
        token=e['token'];order=(token['staff_index']//2,token['image_coordinates'][0])
        if e['kind']=='preserved_note':
            voice=e['source_voice'];key=(voice,e['source_chord_group'])
            if key not in chords:
                item={'kind':'preserved_chord','members':[],'data':e,'order':order};chords[key]=item;streams[voice].append(item)
            chords[key]['members'].append(e)
        else:
            staff=token['staff'];voice='1'if staff=='1'else'5'
            # A local clef is positioned on the shared beam's clock even when
            # the next beam note happens to be printed on the other staff.
            if e['kind']=='clef':
                options=[a for a in attacks if a['system_index']==order[0]]
                if options:voice=min(options,key=lambda a:abs(a['x']-order[1]))['logical_voice']
            streams[voice].append({'kind':e['kind'],'data':e,'order':order})
    initial={}
    for staff in ['1','2']:
        aa=[a for a in attacks if any(h['staff']==staff for h in a['heads'])]
        if not aa:continue
        first=min(aa,key=lambda a:(a['system_index'],a['x']))
        head=next(h for h in first['heads']if h['staff']==staff);clef=head['clef'];initial[staff]=tuple(clef)
        cc=add(attributes,'clef',number=staff,**{'print-object':'no'});add(cc,'sign',clef[0]);add(cc,'line',clef[1])
    timeline={};ends={};span_changes=[];previous_cursor=Fraction(0)
    voices=sorted(streams,key=lambda v:(int(v)if v.isdigit()else 999,v))
    def shift_clock(cursor,wanted):
        d=wanted-cursor
        if d:
            value=abs(d)*division
            if value.denominator!=1:raise ValueError('Cross-staff onset is not representable')
            add(add(measure,'forward'if d>0 else'backup'),'duration',int(value))
        return wanted
    def octave(scope,staff,stop=False):
        direction=add(measure,'direction',placement='above'if scope['direction']==1 else'below')
        dt=add(direction,'direction-type');add(dt,'octave-shift',type='stop'if stop else'down'if scope['direction']==1 else'up',size='8',number=staff);add(direction,'staff',staff)
    for vi,voice in enumerate(voices):
        if vi:shift_clock(previous_cursor,Fraction(0))
        cursor=Fraction(0);endpoint=Fraction(0);events=[];clefs=dict(initial);scopes={}
        items=sorted(streams[voice],key=lambda e:e['order'])
        for item in items:
            kind=item['kind'];data=item['data']
            if kind=='preserved_chord':
                members=sorted(item['members'],key=lambda e:e['source_note_order'])
                if voice not in voices_with_attacks:cursor=shift_clock(cursor,Fraction(members[0]['source_onset']))
                onset=cursor
                for member in members:
                    node=scale_time(ET.fromstring(member['node_xml']),scale)
                    if member is members[0]and node.find('chord')is not None:raise ValueError('Missing copied chord root')
                    measure.append(node)
                    events.append({'kind':'preserved_note','onset':str(onset),'duration':member['duration'],
                                   'staff':node.findtext('staff','1'),'chord':node.find('chord')is not None,
                                   'token_index':member['token']['token_index']})
                    if not member['grace']:endpoint=max(endpoint,onset+Fraction(member['duration']))
                if not members[0]['grace']:cursor+=Fraction(members[0]['duration'])
                continue
            if kind=='clef':
                staff=data['token']['staff'];v=data['token']['rhythm'].split('_')[1];clefs[staff]=(v[0],int(v[1:]),0)
                aa=add(measure,'attributes');cc=add(aa,'clef',number=staff);add(cc,'sign',v[0]);add(cc,'line',v[1:])
                events.append({'kind':'clef','staff':staff,'onset':str(cursor),'value':v});continue
            if kind=='rest':
                node=add(measure,'note');add(node,'rest');d=Fraction(data['duration']);value=d*division
                if value.denominator!=1:raise ValueError('Cross-staff rest cannot be represented')
                add(node,'duration',int(value));add(node,'voice',voice);add(node,'type',data['type'])
                for _ in range(data['dots']):add(node,'dot')
                add(node,'staff',data['token']['staff'])
                events.append({'kind':'rest','onset':str(cursor),'duration':str(d),'staff':data['token']['staff']})
                cursor+=d;endpoint=max(endpoint,cursor);continue
            if kind!='attack':raise ValueError('Unknown source event in cross-staff voice')
            for h in data['heads']:
                staff=h['staff'];wanted=tuple(h['clef'])
                if clefs.get(staff)!=wanted:
                    aa=add(measure,'attributes');cc=add(aa,'clef',number=staff);add(cc,'sign',wanted[0]);add(cc,'line',wanted[1]);clefs[staff]=wanted
                scope=h['octave_scope'][0]if len(h['octave_scope'])==1 else None
                if scopes.get(staff)!=scope:
                    old=scopes.get(staff)
                    if old is not None:octave(graph['octave_spans'][old],staff,True)
                    if scope is not None:octave(graph['octave_spans'][scope],staff)
                    span_changes.append({'staff':staff,'voice':voice,'onset':str(cursor),'from':old,'to':scope});scopes[staff]=scope
            group=bybeam[data['beam_id']];index=next(i for i,a in enumerate(group)if a is data)
            for hi,h in enumerate(sorted(data['heads'],key=lambda h:(h['octave'],'CDEFGAB'.index(h['step'])))):
                node=add(measure,'note')
                if hi:add(node,'chord')
                pitch=add(node,'pitch');add(pitch,'step',h['step'])
                if h['alter']:add(pitch,'alter',h['alter'])
                add(pitch,'octave',h['octave']);value=Fraction(data['duration'])*division
                if value.denominator!=1:raise ValueError('Cross-staff written value cannot be represented')
                add(node,'duration',int(value));add(node,'voice',voice)
                if data.get('measured_tuplet'):add(node,'type',data['type'])
                else:add(node,'type',data['type'],size='cue')
                visible=h.get('visible_glyph_classifier',{}).get('kind')
                names={'sharp':'sharp','natural':'natural','flat':'flat','double_sharp':'double-sharp','double_flat':'flat-flat'}
                if visible in names:add(node,'accidental',names[visible])
                if data.get('measured_tuplet'):
                    ratio=data['measured_tuplet'];tm=add(node,'time-modification');add(tm,'actual-notes',ratio['actual_notes']);add(tm,'normal-notes',ratio['normal_notes']);add(tm,'normal-type',data['type'])
                add(node,'stem',data['stem_direction']);add(node,'staff',h['staff'])
                if not hi:
                    for level in range(1,data['physical_beam_count']+1):
                        left=index>0 and group[index-1]['physical_beam_count']>=level
                        right=index+1<len(group)and group[index+1]['physical_beam_count']>=level
                        mark='continue'if left and right else'end'if left else'begin'if right else'forward hook'if index==0 else'backward hook'
                        add(node,'beam',mark,number=str(level))
                    if data.get('measured_tuplet')and index in[0,len(group)-1]:
                        notation=add(node,'notations')
                        if index==0:add(notation,'tuplet',type='start',number='1',bracket='no',**{'show-number':'actual'})
                        if index==len(group)-1:add(notation,'tuplet',type='stop',number='1')
            events.append({'kind':'attack','onset':str(cursor),'duration':data['duration'],'beam_id':data['beam_id'],
                           'heads':[h['head_id']for h in data['heads']],'physical_staffs':[h['staff']for h in data['heads']]})
            cursor+=Fraction(data['duration']);endpoint=max(endpoint,cursor)
        for staff,scope in scopes.items():
            if scope is not None:octave(graph['octave_spans'][scope],staff,True)
        timeline[voice]=events;ends[voice]=str(endpoint);previous_cursor=cursor
    return timeline,ends,span_changes
