"""Independent score-structure and frozen-first-failure preservation checks."""
import collections,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from xml_events import analyze
before=ROOT/'round25/entrypoints/new-page-on/page-04/source.candidate.musicxml';after=ROOT/'round26/entrypoints/new-page-on/page-04/source.candidate.musicxml'
schema().assertValid(etree.parse(str(after)));_,aa=analyze(before);_,bb=analyze(after)
counter=lambda events:collections.Counter(json.dumps(e,sort_keys=True)for e in events)
assert counter([e for e in aa if e['measure_index']!=5])==counter([e for e in bb if e['measure_index']!=5])
pitch=lambda events:collections.Counter((e['staff'],e['step'],e['alter'],e['octave'])for e in events if e['measure_index']==5 and not e['rest'])
assert pitch(aa)==pitch(bb)
def markings(path):
    root=ET.parse(path).getroot();result=[]
    for pi,part in enumerate(root.findall('part'),1):
        for mi,m in enumerate(part.findall('measure'),1):
            for node in m:
                if node.tag not in ['direction','barline','attributes','print','harmony']:continue
                node=ET.fromstring(ET.tostring(node))
                for d in node.findall('divisions'):node.remove(d)
                for n in node.iter():n.tail=None;n.text=n.text.strip()if n.text and n.text.strip()else None
                result.append((pi,mi,ET.tostring(node)))
    return collections.Counter(result)
assert markings(before)==markings(after)
def note_markings(path):
    root=ET.parse(path).getroot();result=[]
    for pi,part in enumerate(root.findall('part'),1):
        for mi,m in enumerate(part.findall('measure'),1):
            for note in m.findall('note'):
                if note.find('pitch')is None:continue
                pitch=tuple(note.findtext('pitch/'+k,'0')for k in ['step','alter','octave'])
                for node in list(note):
                    if node.tag not in ['tie','notations','lyric','play','listen']:continue
                    node=ET.fromstring(ET.tostring(node))
                    for n in list(node):
                        if n.tag=='tuplet':node.remove(n)
                    if node.tag=='notations'and not len(node):continue
                    for n in node.iter():n.tail=None;n.text=n.text.strip()if n.text and n.text.strip()else None
                    result.append((pi,mi,pitch,ET.tostring(node)))
    return collections.Counter(result)
assert note_markings(before)==note_markings(after)
one=[e for e in bb if e['measure_index']==5 and not e['rest']];assert len(one)==22 and sum(not e['grace']for e in one)==18 and sum(e['grace']for e in one)==4
rests=[e for e in bb if e['measure_index']==5 and e['rest']];assert len(rests)==1 and rests[0]['type']=='32nd'
result={'xsd_valid':True,'other_ten_measure_exact_event_multisets_preserved':True,'pitch_and_staff_inventory_preserved':True,'all_non_note_score_markings_preserved':True,'non_tuplet_note_markings_preserved':True,'source_measure56_notes':22,'timed':18,'small_grace':4,'real_source_rests':1,'source_tuplet_note_fields':sum(e['actual_notes']=='3'and e['normal_notes']=='2'for e in one),'new_omission_or_insertion_of_pitched_heads':False,'whole_score_expression_certified':False}
(ROOT/'round26/structure-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
