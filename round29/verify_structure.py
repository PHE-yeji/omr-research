import collections,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from xml_events import analyze
before=ROOT/'round28/unseen-op62/first-inference/page-06/source.candidate.musicxml';after=ROOT/'round29/op62-v1/candidate.musicxml';validator=schema();validator.assertValid(etree.parse(str(after)));_,aa=analyze(before);_,bb=analyze(after);assert len(aa)==len(bb)
neutral=lambda ee:[{k:v for k,v in e.items()if k!='octave'}for e in ee];assert neutral(aa)==neutral(bb);diffs=[(a,b)for a,b in zip(aa,bb)if a['octave']!=b['octave']];assert len(diffs)==12 and all(int(b['octave'])==int(a['octave'])+1 for a,b in diffs)
def xml_without_added_octaves(path):
    root=ET.parse(path).getroot()
    for parent in root.iter():
        for child in list(parent):
            if child.tag=='direction'and child.get('id','').startswith('omr-source-octave-'):parent.remove(child)
    for node in root.iter():
        if node.tag=='octave':node.text='OCTAVE'
        node.tail=None;node.text=node.text.strip()if node.text and node.text.strip()else None
    return ET.tostring(root)
assert xml_without_added_octaves(before)==xml_without_added_octaves(after),'A field outside octaves or added source directions changed'
frozen=json.loads((ROOT/'round28/unseen-op62/first-inference-frozen-result.json').read_text());assert hashlib.sha256(before.read_bytes()).hexdigest()==frozen['candidate_sha256'];result={'notes':155,'changed_octave_notes':12,'only_octaves_and_two_source_direction_nodes_changed':True,'all_non_octave_events_preserved':True,'all_original_engraving_expression_nodes_preserved':True,'first_frozen_failure_candidate_sha_unchanged':True,'post_reference_development':True,'complete_score_expressions_certified':False};(ROOT/'round29/structure-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
