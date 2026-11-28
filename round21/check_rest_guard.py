"""An unverified rest role must prevent destructive measure replacement."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_measured_backbone import plan
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round21/rest-role-control';OUT.mkdir(exist_ok=True)
s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];model=ROOT/'accidental-cnn/experiment3/model.pt'
p=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp,model);assert len(p['proposals'])==1;mi=p['proposals'][0]['measure']
root=ET.parse(C/'source.musicxml').getroot();m=root.findall('part/measure')[mi-1];div=next(int(a.text)for a in root.findall('part/measure/attributes/divisions'));backup=ET.SubElement(m,'backup');ET.SubElement(backup,'duration').text=str(2*div)
n=ET.SubElement(m,'note');ET.SubElement(n,'rest');ET.SubElement(n,'duration').text=str(2*div);ET.SubElement(n,'voice').text='9';ET.SubElement(n,'type').text='half';ET.SubElement(n,'staff').text='1';changed=OUT/'additional-rest-role.musicxml';ET.ElementTree(root).write(changed,encoding='utf-8',xml_declaration=True)
q=plan(C/'source.png',changed,C/'tokens.json',s,b,sp,model);passed=not any(v['measure']==mi for v in q['proposals'])and any(v['measure']==mi and v['reason']=='source_rest_roles_not_supported'for v in q['review'])
result={'original_proposal':True,'additional_rest_role_blocks_replacement':passed,'no_reference_used':True};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result));assert passed
