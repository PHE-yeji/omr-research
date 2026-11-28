"""Exact old native replay, then source-supported chord decision replay.

Capture the owning writer's source identities directly; no ordinal guessing.
"""
import copy
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
from source_native_chord_flags import ROOT,load,sha
sys.path[:0]=[str(ROOT/'round73'),str(ROOT/'round73/copisteria-source/src'),str(ROOT.parent/'optimal-omr/scripts')]
from copisteria_replay import reading
from copisteria import write
from xml_events import analyze

def emit(case,changes):
    rd=reading(case)
    for c in changes:
        assert rd.tok[c['symbol']].get('chord',0)==c['old_chord_score']
        rd.tok[c['symbol']]['chord']=1.0 if c['new_chord']else 0.0
    owner=write._note;captured=[]
    def tagged(measure,event,*args,**kwargs):
        result=owner(measure,event,*args,**kwargs);n=measure.findall('note')[-1]
        n.set('source-replay-proof',str(len(captured)))
        s=rd.layout.syms[event.si]if 0<=event.si<len(rd.layout.syms)else None
        captured.append({'symbol_index':event.si,'kind':event.kind,'source_staff_index':s.staff if s else None,
            'source_box':list(s.box)if s else None,'written_event':{k:str(getattr(event,k))for k in ['step','octave','alter','typ','dots','voice','chord','grace','dur','x','onset']}})
        return result
    try:
        write._note=tagged;xml=write.write(rd)
    finally:write._note=owner
    root=ET.fromstring(xml);rows=[];seen=Counter()
    for pi,part in enumerate(root.findall('part'),1):
        for mi,m in enumerate(part.findall('measure'),1):
            for n in m.findall('note'):
                tag=n.attrib.pop('source-replay-proof',None);proof=None if tag is None else captured[int(tag)]
                key=(proof['symbol_index']if proof else None,pi,mi,n.findtext('voice','1'),n.findtext('staff','1'))
                seen[key]+=1
                rows.append({'ordinal':len(rows),'part':pi,'measure':mi,'voice':n.findtext('voice','1'),'staff':n.findtext('staff','1'),
                    'pitched':n.find('pitch')is not None,'proof':proof,'identity':[*key,seen[key]]})
    return root,rows

def export(case,plan,output):
    case=Path(case);output=Path(output);output.mkdir(parents=True,exist_ok=False)
    assert not plan['counterexample_source_override']and all(sha(r['path'])==r['sha256']for r in plan['inputs'])
    before,oldrows=emit(case,[]);original=ET.parse(case/'source.musicxml').getroot()
    assert ET.tostring(before)==ET.tostring(original),'Original writer replay is not exact'
    changes=[c for p in plan['proposals']for c in p['changes']]
    after,newrows=emit(case,changes)
    for name,root,rows in [('before',before,oldrows),('after',after,newrows)]:
        file=output/(name+'.musicxml');ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
        events=analyze(file)[1];assert len(events)==len(rows)
        for r,e in zip(rows,events):r['actual_event']=e
        (output/(name+'-provenance.json')).write_text(json.dumps({'notes':rows},indent=2))
    affected=set()
    for change in changes:
        owned=[r for r in oldrows if r['proof']and r['proof']['symbol_index']==change['symbol']]
        assert len(owned)==1,'Ambiguous source symbol/bar ownership'
        affected.add((owned[0]['part'],owned[0]['measure']))
    assert ET.tostring(before.find('part-list'))==ET.tostring(after.find('part-list'))
    assert len(before.findall('part'))==len(after.findall('part'))
    changed=[]
    for pi,(a,b)in enumerate(zip(before.findall('part'),after.findall('part')),1):
        assert len(a.findall('measure'))==len(b.findall('measure'))
        for mi,(am,bm)in enumerate(zip(a.findall('measure'),b.findall('measure')),1):
            if ET.tostring(am)!=ET.tostring(bm):
                assert(pi,mi)in affected,'Unexpected native changes outside source-supported bar'
                changed.append({'part':pi,'measure':mi})
    oldmap={tuple(r['identity']):r for r in oldrows};newmap={tuple(r['identity']):r for r in newrows};assert len(oldmap)==len(oldrows)and len(newmap)==len(newrows)
    removed=oldmap.keys()-newmap.keys();added=newmap.keys()-oldmap.keys();assert not removed,'Native replay dropped another source event'
    moved=[]
    for identity in oldmap.keys()&newmap.keys():
        old,new=oldmap[identity]['actual_event'],newmap[identity]['actual_event']
        if old!=new:moved.append({'identity':list(identity),'old_event':old,'new_event':new})
    result={'candidate':str((output/'after.musicxml').resolve()),'candidate_sha256':sha(output/'after.musicxml'),
        'source_plan':plan,'old_native_replay_exact':True,'changed_measures':changed,'event_changes':moved,
        'new_native_source_events':[newmap[k]for k in sorted(added)],'removed_native_source_events':[],
        'all_other_native_measures_exact':True,'reference_used':False,'whole_score_perfect_support_verified':False}
    (output/'audit.json').write_text(json.dumps(result,indent=2));return result
