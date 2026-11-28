"""Replace only the source-proved interior quarter forward with its real note."""
import copy
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from source_missing_quarter import plan,sha,ROOT
import sys
sys.path.insert(0,str(ROOT/'round9'))
from run_checks import schema
from lxml import etree
from xml_events import analyze

def export(case,candidate,output):
    output=Path(output);assert not output.exists();case,candidate=Path(case),Path(candidate)
    p=plan(case,candidate);assert all(sha(r['path'])==r['sha256']for r in p['inputs'])
    assert not p['source_override_for_counterexample']
    root=ET.parse(candidate).getroot();original=copy.deepcopy(root);notes=list(root.iter('note'))
    identity={id(n):i for i,n in enumerate(notes)};old=analyze(candidate)[1]
    inserted=[]
    for proposal in p['proposals']:
        measure=root.findall('part')[proposal['part']-1].findall('measure')[proposal['measure']-1]
        at=proposal['forward_child_index'];forward=list(measure)[at]
        assert ET.tostring(forward,encoding='unicode')==proposal['forward_xml']
        note=ET.Element('note');pitch=ET.SubElement(note,'pitch');given=proposal['pitch']
        ET.SubElement(pitch,'step').text=given['step']
        if given['alter']:ET.SubElement(pitch,'alter').text=str(given['alter'])
        ET.SubElement(pitch,'octave').text=str(given['octave'])
        ET.SubElement(note,'duration').text=str(proposal['divisions'])
        ET.SubElement(note,'voice').text=proposal['voice'];ET.SubElement(note,'type').text='quarter'
        ET.SubElement(note,'stem').text=proposal['source_value']['stem']['direction']
        if notes[proposal['previous_ordinal']].find('staff')is not None:ET.SubElement(note,'staff').text=proposal['staff']
        note.tail=forward.tail;measure.remove(forward);measure.insert(at,note)
        inserted.append({'proposal':proposal,'node':note,'old_forward':forward})
    output.mkdir(parents=True);file=output/'candidate.musicxml';ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(file)));new=analyze(file)[1];newnodes=list(root.iter('note'))
    added={id(r['node'])for r in inserted}
    assert [e for n,e in zip(newnodes,new)if id(n)not in added]==old
    assert [ET.tostring(n)for n in newnodes if id(n)not in added]==[ET.tostring(n)for n in notes]
    for r in inserted:
        r['new_note_ordinal']=newnodes.index(r['node']);e=new[r['new_note_ordinal']];g=r['proposal']
        assert(e['part'],e['measure_index'],e['onset'],e['duration'],e['voice'],e['staff'])==(g['part'],g['measure'],g['onset'],'1',g['voice'],g['staff'])
        assert(e['step'],int(e['alter']),int(e['octave']))==(g['pitch']['step'],g['pitch']['alter'],g['pitch']['octave'])
    restored=copy.deepcopy(root)
    for r in inserted:
        g=r['proposal'];measure=restored.findall('part')[g['part']-1].findall('measure')[g['measure']-1]
        at=g['forward_child_index'];measure.remove(list(measure)[at]);measure.insert(at,copy.deepcopy(r['old_forward']))
    assert ET.tostring(restored)==ET.tostring(original)
    result={'candidate':str(file.resolve()),'candidate_sha256':sha(file),'source_plan':p,
        'insertions':[{'proposal':r['proposal'],'new_note_ordinal':r['new_note_ordinal'],
            'new_note_xml':ET.tostring(r['node'],encoding='unicode')}for r in inserted],
        'lineage':[{'new_ordinal':i,'old_ordinal':identity.get(id(n))}for i,n in enumerate(newnodes)],
        'all_previous_note_content_and_events_exact':True,'reverse_forward_restoration_exact':True,
        'schema_valid':True,'source_expressions_complete':False,'whole_score_perfect_support_verified':False,'reference_used':False}
    (output/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');return result
