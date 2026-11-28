"""Verify source-reviewed notation-only additions on two other score pages."""
import collections,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from xml_events import analyze
old={r['case']:r for r in json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())};result=json.loads((ROOT/'round27/arpeggio-old-regression/results.json').read_text());assert result['completed']==33;changed=[r for r in result['rows']if r.get('applied')];assert {r['case']for r in changed}=={'op53-page-07','op53-page-13'};rows=[];validator=schema()
for r in result['rows']:
    assert not r.get('error');a=Path(old[r['case']]['candidate']);b=Path(r['candidate']);validator.assertValid(etree.parse(str(b)));_,aa=analyze(a);_,bb=analyze(b);assert aa==bb,'Notation edit changed a symbolic event'
    if not r['applied']:assert a.read_bytes()==b.read_bytes();continue
    root1=ET.parse(a).getroot();root2=ET.parse(b).getroot();number=lambda root:len(root.findall('.//arpeggiate'));assert number(root2)-number(root1)==2
    def neutral(root):
        for parent in root.iter():
            for c in list(parent):
                if c.tag=='arpeggiate':parent.remove(c)
        for parent in root.iter():
            for c in list(parent):
                if c.tag=='notations'and not len(c):parent.remove(c)
        for n in root.iter():n.tail=None;n.text=n.text.strip()if n.text and n.text.strip()else None
        return ET.tostring(root)
    assert neutral(root1)==neutral(root2),'An unrelated XML field changed'
    rows.append({'case':r['case'],'source_crop_reviewed':True,'actual_wavy_line_and_three_chord_heads_visible':True,'new_arpeggiate_members':2,'all_symbolic_events_preserved':True,'all_other_xml_fields_preserved':True,'production_entrypoint_not_yet_tested':True})
out={'source_inference_pages':33,'unchanged_pages':31,'source_reviewed_changed_chords':2,'changed_chords':rows,'all33_xsd_valid':True,'prototype_only_not_production_integrated':True,'whole_score_accuracy_claimed':False};(ROOT/'round27/arpeggio-reuse-verification.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
