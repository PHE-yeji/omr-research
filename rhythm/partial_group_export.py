"""Write verified two-hand partial-tuplet timelines plus shared sustain voice."""
import collections,copy,json,math,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from preserved_staff import scale_time
from source_cadenza import add
from voice_serialization import canonicalize
from xml_events import analyze

def apply(graph,proposals,candidate,output):
    before=analyze(candidate)[1];root=ET.parse(candidate).getroot();part=root.find('part');mm=part.findall('measure')
    grid=math.lcm(*(int(x.text)for x in part.findall('measure/attributes/divisions')),
                  *(Fraction(e[k]).denominator for p in proposals for e in p['timeline']+p['sustains']for k in ['onset','duration']))
    old=1
    for m in mm:
        for c in m:
            if c.tag=='attributes'and c.findtext('divisions'):old=int(c.findtext('divisions'))
            scale_time(c,Fraction(grid,old))
    heads={h['head_id']:(a,h)for a in graph['attacks']for h in a['heads']};rows=[]
    for p in proposals:
        mi=p['measure'];m=mm[mi-1];original=ET.parse(graph['primary']).getroot().findall('part/measure')[mi-1]
        times=[c for previous in mm[:mi]for c in previous.findall('attributes/time')if c.find('senza-misura')is None]
        if not times:times=[c for previous in ET.parse(graph['primary']).getroot().findall('part/measure')[:mi]for c in previous.findall('attributes/time')if c.find('senza-misura')is None]
        meter=copy.deepcopy(times[-1]);prints=[copy.deepcopy(c)for c in m.findall('print')];barlines=[copy.deepcopy(c)for c in m.findall('barline')];attributes=[]
        for attrs in m.findall('attributes'):
            for c in attrs:
                if c.tag not in ['time','clef','divisions']:attributes.append(copy.deepcopy(c))
        m[:]=[];m.attrib.pop('implicit',None)
        for c in prints:m.append(c)
        attrs=add(m,'attributes');add(attrs,'divisions',grid)
        for c in attributes:attrs.append(c)
        attrs.append(meter)
        for staff in ['1','2']:
            first=min((e for e in p['timeline']if e['staff']==staff),key=lambda e:Fraction(e['onset']));h=heads[first['head_id']][1]
            cc=add(attrs,'clef',number=staff,**{'print-object':'no'});add(cc,'sign',h['clef'][0]);add(cc,'line',h['clef'][1])
        def direction(scope,staff,stop=False):
            d=add(m,'direction',placement='above'if scope['direction']==1 else'below');dt=add(d,'direction-type');add(dt,'octave-shift',type='stop'if stop else'down'if scope['direction']==1 else'up',size='8',number=staff);add(d,'staff',staff)
        cursor=Fraction(0)
        for staff in ['1','2']:
            if cursor:add(add(m,'backup'),'duration',int(cursor*grid));cursor=Fraction(0)
            voice='1'if staff=='1'else'5';events=sorted((e for e in p['timeline']if e['staff']==staff),key=lambda e:Fraction(e['onset']));scope_id=None
            for grace in [e for e in p['graces']if e['staff']==staff]:
                old_grace=next(e for e in graph['extra_events']if e['kind']=='preserved_note'and e.get('grace')and e['token']['token_index']==grace['source_token_index'])
                n=ET.fromstring(old_grace['node_xml']);n.find('voice').text=voice;m.append(n)
            for index,e in enumerate(events):
                assert Fraction(e['onset'])==cursor
                a,h=heads[e['head_id']];scopes=h.get('octave_scope',[]);new=scopes[0]if len(scopes)==1 else None
                if scope_id!=new:
                    if scope_id is not None:direction(graph['octave_spans'][scope_id],staff,True)
                    if new is not None:direction(graph['octave_spans'][new],staff)
                    scope_id=new
                n=add(m,'note');pitch=add(n,'pitch');add(pitch,'step',h['step'])
                if h['alter']:add(pitch,'alter',h['alter'])
                add(pitch,'octave',h['octave']);add(n,'duration',int(Fraction(e['duration'])*grid));add(n,'voice',voice);add(n,'type',e['type'])
                if e['actual_notes']:
                    tm=add(n,'time-modification');add(tm,'actual-notes',e['actual_notes']);add(tm,'normal-notes',e['normal_notes']);add(tm,'normal-type',e['type'])
                add(n,'stem',a['stem_direction']);add(n,'staff',staff)
                for level in range(1,e['physical_beam_count']+1):
                    left=index>0 and heads[events[index-1]['head_id']][0]['beam_id']==a['beam_id']and events[index-1]['physical_beam_count']>=level
                    right=index+1<len(events)and heads[events[index+1]['head_id']][0]['beam_id']==a['beam_id']and events[index+1]['physical_beam_count']>=level
                    add(n,'beam','continue'if left and right else'end'if left else'begin'if right else'forward hook',number=str(level))
                if e['group_id'] is not None:
                    same=[x for x in events if x['group_id']==e['group_id']]
                    if e is same[0]or e is same[-1]:
                        notations=add(n,'notations')
                        if e is same[0]:add(notations,'tuplet',type='start',number='1',bracket='no',**{'show-number':'actual'})
                        if e is same[-1]:add(notations,'tuplet',type='stop',number='1')
                cursor+=Fraction(e['duration'])
            if scope_id is not None:direction(graph['octave_spans'][scope_id],staff,True)
        for sustain in p['sustains']:
            start=Fraction(sustain['onset']);delta=start-cursor
            if delta:add(add(m,'forward'if delta>0 else'backup'),'duration',int(abs(delta)*grid))
            h=heads[sustain['head_id']][1];n=add(m,'note');pitch=add(n,'pitch');add(pitch,'step',h['step'])
            if h['alter']:add(pitch,'alter',h['alter'])
            add(pitch,'octave',h['octave']);add(n,'duration',grid);add(n,'voice','9');add(n,'type','quarter');add(n,'stem','up');add(n,'staff',sustain['staff']);cursor=start+1
        for c in barlines:m.append(c)
        rows.append({'measure':mi,'source_normal_heads':len(p['timeline']),'shared_sustain_roles':len(p['sustains']),'source_graces':len(p['graces']),'endpoints':p['endpoints']})
    ET.ElementTree(root).write(output,encoding='utf-8',xml_declaration=True);canonicalize(output,output)
    after=analyze(output)[1];targets={p['measure']for p in proposals}
    count=lambda ee:collections.Counter(json.dumps(e,sort_keys=True)for e in ee if e['measure_index']not in targets)
    assert count(before)==count(after),'Untargeted musical events changed'
    return {'changed_measures':rows,'untargeted_events_preserved':True,'reference_used':False}
