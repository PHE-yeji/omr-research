"""Read actual beam connections for the root of each restored source chord."""
import sys
import copy
import json
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2
import numpy as np
from source_chord_gap import ROOT,load,sha
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from beam_graph import physical_line

def plan(case,audit,gray=None):
    case=Path(case)
    if gray is None:gray=cv2.imread(str(case/'source.png'),0)
    ink=(gray<130).astype(np.uint8)*255;notes=list(ET.parse(audit['source_plan']['candidate']).getroot().iter('note'))
    mapping={r['old_ordinal']:r['new_ordinal']for r in audit['lineage']if r['old_ordinal']is not None};result=[]
    for r in audit['insertions']:
        p=r['proposal'];u=p['unit'];target=p['bodies'][0]['source_value'];up=target['stem']['direction']=='up';connections=[]
        for neighbor in p['source_primary_beam_voice_links']:
            side=neighbor['side'];nv=neighbor['source_neighbor_value'];a,b=target['stack']['strokes'],nv['stack']['strokes']
            if not up:a=list(reversed(a));b=list(reversed(b))
            links=[]
            for level,(s,t)in enumerate(zip(a,b),1):
                points=sorted([(target['stem']['x'],s['y']),(nv['stem']['x'],t['y'])]);rail=physical_line(ink,[*points[0],*points[1]],u)
                if rail:links.append({'level':level,'source_rail':rail})
            sample_ordinal=p['previous_ordinal'if side=='before'else'next_ordinal'];oldordinal=sample_ordinal
            while notes[oldordinal].find('chord')is not None:
                assert oldordinal>0
                previous=notes[oldordinal-1]
                assert all(previous.findtext(k,'1')==notes[sample_ordinal].findtext(k,'1')for k in ['voice','staff','duration'])
                oldordinal-=1
            n=notes[oldordinal]
            connections.append({'side':side,'old_ordinal':oldordinal,'new_ordinal':mapping[oldordinal],'old_beams':{b.get('number'):b.text for b in n.findall('beam')},'links':links})
        left={l['level']for n in connections if n['side']=='before'for l in n['links']};right={l['level']for n in connections if n['side']=='after'for l in n['links']}
        if 1 not in left|right:continue
        beams={}
        for level in range(1,target['stack']['count']+1):
            kind='continue'if level in left and level in right else'end'if level in left else'begin'if level in right else'backward hook'if target['stack']['sample_side']<0 else'forward hook'
            beams[str(level)]=kind
        changes=[]
        for n in connections:
            updated=dict(n['old_beams'])
            for l in n['links']:
                k=str(l['level']);old=updated.get(k)
                if n['side']=='before':updated[k]='begin'if old in [None,'begin','forward hook','backward hook']else'continue'
                else:updated[k]='end'if old in [None,'end','forward hook','backward hook']else'continue'
            if updated!=n['old_beams']:changes.append({'new_ordinal':n['new_ordinal'],'old_beams':n['old_beams'],'new_beams':updated})
        result.append({'part':p['part'],'measure':p['measure'],'new_note_ordinal':r['new_note_ordinals'][0],'new_chord_ordinals':r['new_note_ordinals'],
            'new_beams':beams,'neighbor_changes':changes,'source_connections':connections,'source_value':target,'reference_used':False})
    return result

def export(case,source_audit,output):
    sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
    from run_checks import schema
    from lxml import etree
    from xml_events import analyze
    source_audit=Path(source_audit);audit=load(source_audit);file=Path(audit['candidate']);assert sha(file)==audit['candidate_sha256']
    root=ET.parse(file).getroot();oldroot=copy.deepcopy(root);notes=list(root.iter('note'));proposals=plan(case,audit);edits=[]
    def replace(index,new):
        n=notes[index];edits.append({'ordinal':index,'old_note_xml':ET.tostring(n,encoding='unicode'),'new_beams':new})
        for b in n.findall('beam'):n.remove(b)
        at=next((i for i,c in enumerate(n)if c.tag in ['notations','lyric','play','listen']),len(n))
        for k,v in sorted(new.items(),key=lambda p:int(p[0])):
            b=ET.Element('beam',number=k);b.text=v;n.insert(at,b);at+=1
    for p in proposals:
        replace(p['new_note_ordinal'],p['new_beams'])
        for c in p['neighbor_changes']:replace(c['new_ordinal'],c['new_beams'])
    output=Path(output);output.mkdir(parents=True,exist_ok=False);target=output/'candidate.musicxml';ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(target)));assert analyze(file)==analyze(target)
    restore=copy.deepcopy(root);nn=list(restore.iter('note'));parents={id(c):m for m in restore.iter()for c in m}
    for e in reversed(edits):
        n=nn[e['ordinal']];m=parents[id(n)];at=list(m).index(n);replacement=ET.fromstring(e['old_note_xml']);replacement.tail=n.tail;m.remove(n);m.insert(at,replacement)
    assert ET.tostring(restore)==ET.tostring(oldroot)
    result={'candidate':str(target.resolve()),'candidate_sha256':sha(target),'source_audit':str(source_audit),'source_audit_sha256':sha(source_audit),
        'proposals':proposals,'beam_edits':edits,'all_music_events_and_lyrics_exact':True,'reverse_beam_restoration_exact':True,'schema_valid':True,'reference_used':False,'source_expressions_complete':False,'whole_score_perfect_support_verified':False}
    (output/'audit.json').write_text(json.dumps(result,indent=2));return result
