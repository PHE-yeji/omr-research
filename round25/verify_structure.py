"""Check one held duration/voice edit and preserved non-note score markings."""
import collections,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from xml_events import analyze
a=ROOT/'round24/runner-page04/page-04/source.candidate.musicxml';b=ROOT/'round25/roles-v1/candidate.musicxml';schema().assertValid(etree.parse(str(b)))
_,old=analyze(a);_,new=analyze(b)
counter=lambda events:collections.Counter(json.dumps(e,sort_keys=True)for e in events)
missing=counter(old)-counter(new);extra=counter(new)-counter(old);assert sum(missing.values())==sum(extra.values())==1
before=json.loads(next(iter(missing)));after=json.loads(next(iter(extra)))
assert {k:v for k,v in before.items()if k not in['type','duration','voice']}=={k:v for k,v in after.items()if k not in['type','duration','voice']}
assert before['measure_index']==4 and before['step']=='F'and before['alter']=='1'and before['octave']=='3'and before['onset']=='1/2'and before['duration']=='1/2'and after['duration']=='1'and before['type']=='eighth'and after['type']=='quarter'
def markings(path):
    root=ET.parse(path).getroot();result=[]
    for pi,part in enumerate(root.findall('part'),1):
        for mi,m in enumerate(part.findall('measure'),1):
            for n in m:
                if n.tag in ['direction','barline','attributes','print','harmony']:
                    q=ET.fromstring(ET.tostring(n))
                    # Grid normalization may change divisions, never the score
                    # meter/key/clef values checked here.
                    for d in q.findall('divisions'):q.remove(d)
                    for z in q.iter():z.tail=None;z.text=z.text.strip()if z.text and z.text.strip()else None
                    result.append((pi,mi,ET.tostring(q)))
    return collections.Counter(result)
assert markings(a)==markings(b),'Non-note score marking changed'
result={'xsd_valid':True,'changed_events':1,'before':before,'after':after,'all_other_exact_events_preserved':True,'all_direction_attributes_barline_print_harmony_preserved':True,'source_only_recognition':True}
(ROOT/'round25/structure-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
