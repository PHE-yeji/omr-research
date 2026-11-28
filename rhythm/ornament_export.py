"""Editable editorial ornament encoding; no fixed small-note tuplet duration."""
import collections,copy,json,math,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from source_cadenza import add
from preserved_staff import scale_time
from voice_serialization import canonicalize
from xml_events import analyze

def apply(graph,proposals,candidate,output):
    before=analyze(candidate)[1];root=ET.parse(candidate).getroot();part=root.find('part');mm=part.findall('measure');grid=math.lcm(*(int(x.text)for x in part.findall('measure/attributes/divisions')),4)
    old=1
    for m in mm:
        for c in m:
            if c.tag=='attributes'and c.findtext('divisions'):old=int(c.findtext('divisions'))
            scale_time(c,Fraction(grid,old))
    audits=[]
    for p in proposals:
        mi=p['measure'];m=mm[mi-1];times=[c for prev in mm[:mi]for c in prev.findall('attributes/time')if c.find('senza-misura')is None]
        if not times:raise ValueError('No measured companion context')
        meter=copy.deepcopy(times[-1]);saved=[copy.deepcopy(c)for a in m.findall('attributes')for c in a if c.tag not in ['time','clef','divisions']];prints=[copy.deepcopy(c)for c in m.findall('print')];bars=[copy.deepcopy(c)for c in m.findall('barline')]
        m[:]=[];m.attrib.pop('implicit',None)
        for c in prints:m.append(c)
        attrs=add(m,'attributes');add(attrs,'divisions',grid)
        for c in saved:attrs.append(c)
        attrs.append(meter)
        for staff,head in [(p['ornament_staff'],p['groups'][0]['heads'][0]),(p['ordinary_staff'],p['companion'][0]['head'])]:
            cc=add(attrs,'clef',number=staff,**{'print-object':'no'});add(cc,'sign',head['clef'][0]);add(cc,'line',head['clef'][1])
        d=add(m,'direction',placement='above');dt=add(d,'direction-type');add(dt,'words','Editorial: small-note groups have free timing; no fixed tuplet ratio or performance duration is asserted.');add(d,'staff',p['ornament_staff'])
        cursor=Fraction(0);scope=None
        def change_scope(new,staff):
            nonlocal scope
            if new==scope:return
            for identifier,stop in [(scope,True),(new,False)]:
                if identifier is None:continue
                span=graph['octave_spans'][identifier];di=add(m,'direction',placement='above'if span['direction']==1 else'below');dt=add(di,'direction-type');add(dt,'octave-shift',type='stop'if stop else'down'if span['direction']==1 else'up',size='8',number=staff);add(di,'staff',staff)
            scope=new
        def scope_for(h):return h['octave_scope'][0]if len(h.get('octave_scope',[]))==1 else None
        def pitched(h,staff,voice,type_,duration=None,grace=False,dotted=False,stem=None):
            n=add(m,'note')
            if grace:add(n,'grace',slash='no')
            pp=add(n,'pitch');add(pp,'step',h['step'])
            if h['alter']:add(pp,'alter',h['alter'])
            add(pp,'octave',h['octave'])
            if duration is not None:add(n,'duration',int(Fraction(duration)*grid))
            add(n,'voice',voice);add(n,'type',type_)
            if dotted:add(n,'dot')
            if stem:add(n,'stem',stem)
            add(n,'staff',staff);return n
        for i,principal in enumerate(p['principals']):
            assert Fraction(principal['onset'])==cursor
            if principal['kind']=='opening_chord':
                change_scope(None,p['ornament_staff'])
                for e in sorted(principal['events'],key=lambda e:e.get('source_note_order',0)):
                    n=ET.fromstring(e['node_xml']);n.find('duration').text=str(int(Fraction(principal['duration'])*grid));n.find('voice').text='1'
                    # Original tie starts point into the ornament. Retain as
                    # source notation; full tie performance is not certified.
                    m.append(n)
            else:
                h=principal['head'];change_scope(scope_for(h),p['ornament_staff']);pitched(h,p['ornament_staff'],'1','quarter',principal['duration'],dotted=True,stem=h['stem_direction'])
            cursor+=Fraction(principal['duration']);group=p['groups'][i]
            for j,h in enumerate(group['heads']):
                change_scope(scope_for(h),p['ornament_staff']);n=pitched(h,p['ornament_staff'],'1','16th',grace=True,stem='up')
                for level in [1,2]:add(n,'beam','begin'if j==0 else'end'if j==len(group['heads'])-1 else'continue',number=str(level))
        change_scope(None,p['ornament_staff'])
        add(add(m,'backup'),'duration',int(cursor*grid));cursor=Fraction(0)
        for i,e in enumerate(p['companion']):
            assert Fraction(e['onset'])==cursor
            n=pitched(e['head'],p['ordinary_staff'],'5',e['type'],e['duration'],stem=e['stem_direction'])
            left=i>0 and p['companion'][i-1]['beam_id']==e['beam_id'];right=i+1<len(p['companion'])and p['companion'][i+1]['beam_id']==e['beam_id']
            for level in [1,2]:add(n,'beam','continue'if left and right else'end'if left else'begin'if right else'forward hook',number=str(level))
            cursor+=Fraction(e['duration'])
        assert cursor==Fraction(p['meter_quarters'])
        for c in bars:m.append(c)
        audits.append({'measure':mi,'ordinary_companion_notes':len(p['companion']),'small_source_heads':sum(len(g['heads'])for g in p['groups']),
            'held_principals':len(p['principals']),'editorial_grace_encoding':True,'fixed_tuplet_ratio':None,'ornament_performance_seconds':None,
            'principal_timing_is_written_skeleton_not_unique_performance_claim':True,'source_prefix_chord_independently_certified':False})
    ET.ElementTree(root).write(output,encoding='utf-8',xml_declaration=True);canonicalize(output,output);after=analyze(output)[1];targets={p['measure']for p in proposals}
    count=lambda ee:collections.Counter(json.dumps(e,sort_keys=True)for e in ee if e['measure_index']not in targets)
    assert count(before)==count(after)
    return {'measures':audits,'untargeted_events_preserved':True,'reference_used':False,'automatic_publication_approved':False}
