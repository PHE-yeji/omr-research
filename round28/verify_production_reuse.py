import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from xml_events import analyze
old={r['case']:r for r in json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())};data=json.loads((ROOT/'round28/production-old-regression/results.json').read_text());assert data['completed']==33
changed=[r for r in data['rows']if r.get('applied')];assert {r['case']for r in changed}=={'op53-page-07','op53-page-13'}
validator=schema();rows=[]
def neutral(root):
    for parent in root.iter():
        for child in list(parent):
            if child.tag=='arpeggiate':parent.remove(child)
    for parent in root.iter():
        for child in list(parent):
            if child.tag=='notations'and not len(child):parent.remove(child)
    for node in root.iter():node.tail=None;node.text=node.text.strip()if node.text and node.text.strip()else None
    return ET.tostring(root)
for r in data['rows']:
    assert not r.get('error');before=Path(old[r['case']]['candidate']);after=Path(r['candidate']);validator.assertValid(etree.parse(str(after)));_,aa=analyze(before);_,bb=analyze(after);assert aa==bb
    assert after.read_bytes()==(ROOT/'round27/arpeggio-old-regression'/r['case']/'candidate.musicxml').read_bytes()
    if not r['applied']:assert before.read_bytes()==after.read_bytes();continue
    ra,rb=ET.parse(before).getroot(),ET.parse(after).getroot();assert len(rb.findall('.//arpeggiate'))-len(ra.findall('.//arpeggiate'))==2;assert neutral(ra)==neutral(rb)
    rows.append({'case':r['case'],'source_crop_reviewed_in_round27':True,'new_arpeggiate_members':2,'all_event_fields_and_other_xml_preserved':True})
out={'production_source_inference_pages':33,'unchanged_pages':31,'source_reviewed_changed_chords':2,'changed_chords':rows,'all33_xsd_valid':True,'all33_match_prior_verified_prototype':True,'all_event_fields_preserved':True,'whole_score_accuracy_claimed':False};(ROOT/'round28/production-reuse-verification.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
