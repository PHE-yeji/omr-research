"""Replace source-proved interior forwards, keeping old nodes/events exact."""
import copy
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
from source_explicit_gap import plan,sha,ROOT
sys.path.insert(0,str(ROOT/'round9'))
from run_checks import schema
from lxml import etree
from xml_events import analyze

def export(case,candidate,output):
    output=Path(output);assert not output.exists();candidate=Path(candidate)
    p=plan(case,candidate);assert not p['counterexample_source_override']
    assert all(sha(r['path'])==r['sha256']for r in p['inputs'])
    root=ET.parse(candidate).getroot();original=copy.deepcopy(root);notes=list(root.iter('note'));old=analyze(candidate)[1]
    identity={id(n):i for i,n in enumerate(notes)};insertions=[]
    for g in p['proposals']:
        m=root.findall('part')[g['part']-1].findall('measure')[g['measure']-1];at=g['forward_child_index'];forward=list(m)[at]
        assert ET.tostring(forward,encoding='unicode')==g['forward_xml']
        n=ET.Element('note');pitch=ET.SubElement(n,'pitch')
        ET.SubElement(pitch,'step').text=g['pitch']['step']
        if g['pitch']['alter']:ET.SubElement(pitch,'alter').text=str(g['pitch']['alter'])
        ET.SubElement(pitch,'octave').text=str(g['pitch']['octave'])
        rawduration=F(g['duration'])*g['divisions'];assert rawduration.denominator==1
        ET.SubElement(n,'duration').text=str(rawduration.numerator)
        ET.SubElement(n,'voice').text=g['voice'];ET.SubElement(n,'type').text=g['type']
        if g.get('explicit_accidental'):
            ET.SubElement(n,'accidental').text={'sharp':'sharp','flat':'flat','natural':'natural','double_sharp':'double-sharp','double_flat':'flat-flat'}[g['explicit_accidental']['kind']]
        ET.SubElement(n,'stem').text=g['source_value']['stem']['direction']
        if notes[g['previous_ordinal']].find('staff')is not None:ET.SubElement(n,'staff').text=g['staff']
        n.tail=forward.tail;m.remove(forward);m.insert(at,n)
        insertions.append({'proposal':g,'node':n,'forward':forward})
    output.mkdir(parents=True);file=output/'candidate.musicxml';ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(file)));new=analyze(file)[1];newnodes=list(root.iter('note'));added={id(r['node'])for r in insertions}
    assert [e for n,e in zip(newnodes,new)if id(n)not in added]==old
    assert [ET.tostring(n)for n in newnodes if id(n)not in added]==[ET.tostring(n)for n in notes]
    for r in insertions:
        g=r['proposal'];r['new_note_ordinal']=newnodes.index(r['node']);e=new[r['new_note_ordinal']]
        assert(e['part'],e['measure_index'],e['onset'],e['duration'],e['voice'],e['staff'])==(g['part'],g['measure'],g['onset'],g['duration'],g['voice'],g['staff'])
        assert(e['step'],int(e['alter']),int(e['octave']))==(g['pitch']['step'],g['pitch']['alter'],g['pitch']['octave'])
    restored=copy.deepcopy(root)
    for r in insertions:
        g=r['proposal'];m=restored.findall('part')[g['part']-1].findall('measure')[g['measure']-1];at=g['forward_child_index']
        m.remove(list(m)[at]);m.insert(at,copy.deepcopy(r['forward']))
    assert ET.tostring(restored)==ET.tostring(original)
    audit={'candidate':str(file.resolve()),'candidate_sha256':sha(file),'source_plan':p,
        'insertions':[{'proposal':r['proposal'],'new_note_ordinal':r['new_note_ordinal'],'new_note_xml':ET.tostring(r['node'],encoding='unicode')}for r in insertions],
        'lineage':[{'new_ordinal':i,'old_ordinal':identity.get(id(n))}for i,n in enumerate(newnodes)],
        'all_previous_note_content_and_events_exact':True,'reverse_forward_restoration_exact':True,'schema_valid':True,
        'beam_group_notation_and_source_expressions_complete':False,'reference_used':False,'whole_score_perfect_support_verified':False}
    (output/'audit.json').write_text(json.dumps(audit,indent=2));return audit
