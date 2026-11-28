"""Restore beam memberships from actual continuous source rails, not counts."""
import copy
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2
import numpy as np
from source_explicit_gap import ROOT,sha,load
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_backbone_values import read as value
from beam_graph import physical_line
from xml_events import analyze
from run_checks import schema
from lxml import etree

def plan(case,audit,gray=None):
    case=Path(case);folder=f'{case.parent.name}/{case.name}'
    if gray is None:gray=cv2.imread(str(case/'source.png'),0)
    ink=(gray<130).astype(np.uint8)*255
    seg=load(ROOT/'round72/homr-first-v1'/folder/'segmentation.json')
    source=Path(audit['source_plan']['candidate']);notes=list(ET.parse(source).getroot().iter('note'))
    removed={int(i)for i,r in load(ROOT/'round74/combined-candidates-v2'/folder/'audit.json')['synthetic_tail_changes'].items()if r['remove']}
    native=[r for i,r in enumerate(load(ROOT/'round73/source-provenance-v1'/folder/'provenance.json')['notes'])if i not in removed]
    prior=[None if r['old_ordinal']is None else native[r['old_ordinal']]for r in load(ROOT/'round78/music-recovery-v1'/folder/'audit.json')['lineage']]
    previous=[None if r['old_ordinal']is None else prior[r['old_ordinal']]for r in load(ROOT/'round79/music-recovery-v1'/folder/'audit.json')['lineage']]
    mapping={r['old_ordinal']:r['new_ordinal']for r in audit['lineage']if r['old_ordinal']is not None}
    result=[]
    for insertion in audit['insertions']:
        p=insertion['proposal'];u=p['unit'];staff=seg['staffs'][p['physical_staff']];up=p['source_value']['stem']['direction']=='up'
        target=value(gray,p['independent_head'],staff,u,up,p['type'],0)
        if not target:continue
        neighbors=[]
        for label,key in [('before','previous_ordinal'),('after','next_ordinal')]:
            oldindex=p[key];owner=previous[oldindex]
            if not owner or not owner.get('proof')or not owner['proof'].get('source_box'):continue
            q=owner['proof']['source_box'];head={'center':[(q[0]+q[2])/2,(q[1]+q[3])/2],'size':[q[2]-q[0],q[3]-q[1]]}
            n=notes[oldindex];v=value(gray,head,staff,u,up,n.findtext('type'),len(n.findall('dot')));links=[]
            if v and v['stack']['count']:
                a,b=target['stack']['strokes'],v['stack']['strokes']
                if not up:a=list(reversed(a));b=list(reversed(b))
                for level,(s,t)in enumerate(zip(a,b),1):
                    points=sorted([(target['stem']['x'],s['y']),(v['stem']['x'],t['y'])])
                    rail=physical_line(ink,[*points[0],*points[1]],u)
                    if rail:links.append({'level':level,'source_rail':rail})
            neighbors.append({'side':label,'input_ordinal':oldindex,'new_ordinal':mapping[oldindex],
                'old_beams':{b.get('number'):b.text for b in n.findall('beam')},'links':links,'source_value':v})
        left={l['level']for n in neighbors if n['side']=='before'for l in n['links']}
        right={l['level']for n in neighbors if n['side']=='after'for l in n['links']}
        if 1 not in left|right:continue
        beams={}
        for level in range(1,target['stack']['count']+1):
            if level in left and level in right:kind='continue'
            elif level in left:kind='end'
            elif level in right:kind='begin'
            else:kind='backward hook'if target['stack']['sample_side']<0 else'forward hook'
            beams[str(level)]=kind
        changes=[]
        for n in neighbors:
            updated=dict(n['old_beams'])
            for l in n['links']:
                k=str(l['level']);old=updated.get(k)
                if n['side']=='before':updated[k]='begin'if old in [None,'forward hook','backward hook','begin']else'continue'
                else:updated[k]='end'if old in [None,'forward hook','backward hook','end']else'continue'
            if updated!=n['old_beams']:changes.append({'new_ordinal':n['new_ordinal'],'old_beams':n['old_beams'],'new_beams':updated})
        result.append({'part':p['part'],'measure':p['measure'],'new_note_ordinal':insertion['new_note_ordinal'],
            'new_beams':beams,'neighbor_changes':changes,'source_neighbors':neighbors,'source_value':target,
            'reference_used':False,'source_pixels_read':True})
    return result

def export(case,source_audit,output):
    source_audit=Path(source_audit);audit=load(source_audit);file=Path(audit['candidate']);assert sha(file)==audit['candidate_sha256']
    output=Path(output);assert not output.exists();root=ET.parse(file).getroot();original=copy.deepcopy(root);notes=list(root.iter('note'));edits=[]
    proposals=plan(case,audit)
    def replace(index,new):
        note=notes[index];saved=copy.deepcopy(note)
        for b in note.findall('beam'):note.remove(b)
        at=next((i for i,c in enumerate(note)if c.tag in ['notations','lyric','play','listen']),len(note))
        for number,kind in sorted(new.items(),key=lambda p:int(p[0])):
            b=ET.Element('beam',number=number);b.text=kind;note.insert(at,b);at+=1
        edits.append({'ordinal':index,'old_note_xml':ET.tostring(saved,encoding='unicode'),'new_beams':new})
    for p in proposals:
        replace(p['new_note_ordinal'],p['new_beams'])
        for c in p['neighbor_changes']:replace(c['new_ordinal'],c['new_beams'])
    output.mkdir(parents=True);candidate=output/'candidate.musicxml';ET.ElementTree(root).write(candidate,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(candidate)));assert analyze(file)==analyze(candidate)
    restored=copy.deepcopy(root);restored_notes=list(restored.iter('note'));parents={id(c):m for m in restored.iter()for c in m}
    for e in reversed(edits):
        old=restored_notes[e['ordinal']];parent=parents[id(old)];at=list(parent).index(old)
        replacement=ET.fromstring(e['old_note_xml']);replacement.tail=old.tail;parent.remove(old);parent.insert(at,replacement)
    assert ET.tostring(restored)==ET.tostring(original)
    result={'candidate':str(candidate.resolve()),'candidate_sha256':sha(candidate),'source_audit':str(source_audit),'source_audit_sha256':sha(source_audit),
        'proposals':proposals,'beam_edits':edits,'all_music_events_and_lyrics_exact':True,'reverse_beam_restoration_exact':True,'schema_valid':True,
        'source_expressions_complete':False,'reference_used':False,'whole_score_perfect_support_verified':False}
    (output/'audit.json').write_text(json.dumps(result,indent=2));return result
