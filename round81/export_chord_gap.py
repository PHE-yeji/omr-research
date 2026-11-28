"""Fill one forward slot with source bodies as one simultaneous chord."""
import copy
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
from source_chord_gap import ROOT,load,sha,plan
sys.path.insert(0,str(ROOT/'round9'))
from run_checks import schema
from lxml import etree
from xml_events import analyze

def export(case,candidate,output):
    output=Path(output);assert not output.exists();candidate=Path(candidate);p=plan(case,candidate)
    assert not p['counterexample_source_override']and all(sha(r['path'])==r['sha256']for r in p['inputs'])
    root=ET.parse(candidate).getroot();oldroot=copy.deepcopy(root);oldnodes=list(root.iter('note'));oldevents=analyze(candidate)[1];identities={id(n):i for i,n in enumerate(oldnodes)};insertions=[]
    for g in sorted(p['proposals'],key=lambda p:(p['part'],p['measure'],p['forward_child_index']),reverse=True):
        m=root.findall('part')[g['part']-1].findall('measure')[g['measure']-1];at=g['forward_child_index'];old=list(m)[at]
        assert ET.tostring(old,encoding='unicode')==g['forward_xml'];new=[];duration=F(g['duration'])*g['divisions'];assert duration.denominator==1
        for i,b in enumerate(g['bodies']):
            n=ET.Element('note')
            if i:ET.SubElement(n,'chord')
            pitch=ET.SubElement(n,'pitch');ET.SubElement(pitch,'step').text=b['pitch']['step']
            if b['pitch']['alter']:ET.SubElement(pitch,'alter').text=str(b['pitch']['alter'])
            ET.SubElement(pitch,'octave').text=str(b['pitch']['octave']);ET.SubElement(n,'duration').text=str(duration.numerator)
            ET.SubElement(n,'voice').text=g['voice'];ET.SubElement(n,'type').text=g['type'];ET.SubElement(n,'stem').text=g['source_cluster']['actual_common_stem']['direction']
            if oldnodes[g['previous_ordinal']].find('staff')is not None:ET.SubElement(n,'staff').text=g['staff']
            n.tail=old.tail;new.append(n)
        m.remove(old)
        for i,n in enumerate(new):m.insert(at+i,n)
        insertions.append({'proposal':g,'nodes':new,'old_forward':old})
    output.mkdir(parents=True);file=output/'candidate.musicxml';ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(file)));current=list(root.iter('note'));events=analyze(file)[1];newids={id(n)for r in insertions for n in r['nodes']}
    assert [ET.tostring(n)for n in current if id(n)not in newids]==[ET.tostring(n)for n in oldnodes]
    assert [e for n,e in zip(current,events)if id(n)not in newids]==oldevents
    for r in insertions:
        g=r['proposal'];r['new_note_ordinals']=[current.index(n)for n in r['nodes']]
        for i,ordinal in enumerate(r['new_note_ordinals']):
            e=events[ordinal];b=g['bodies'][i]
            assert(e['part'],e['measure_index'],e['voice'],e['staff'],e['onset'],e['duration'],e['chord'])==(g['part'],g['measure'],g['voice'],g['staff'],g['onset'],g['duration'],i>0)
            assert(e['step'],int(e['alter']),int(e['octave']))==(b['pitch']['step'],b['pitch']['alter'],b['pitch']['octave'])
    restore=copy.deepcopy(root);nodes=list(restore.iter('note'));parents={id(c):m for m in restore.iter()for c in m}
    for r in insertions:
        group=[nodes[i]for i in r['new_note_ordinals']];m=parents[id(group[0])];at=list(m).index(group[0])
        for n in group:m.remove(n)
        m.insert(at,copy.deepcopy(r['old_forward']))
    assert ET.tostring(restore)==ET.tostring(oldroot)
    audit={'candidate':str(file.resolve()),'candidate_sha256':sha(file),'source_plan':p,'insertions':[{'proposal':r['proposal'],'new_note_ordinals':r['new_note_ordinals']}for r in insertions],
        'lineage':[{'new_ordinal':i,'old_ordinal':identities.get(id(n))}for i,n in enumerate(current)],
        'all_previous_note_nodes_and_events_exact':True,'reverse_forward_restoration_exact':True,'schema_valid':True,'reference_used':False,'source_expressions_complete':False,'whole_score_perfect_support_verified':False}
    (output/'audit.json').write_text(json.dumps(audit,indent=2));return audit
