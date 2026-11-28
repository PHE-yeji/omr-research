import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from homr_xml_boundaries import repair_tree,canonical
root=ET.fromstring('<score-partwise><part id="P1"><measure number="1"><note><rest/><duration>1</duration></note></measure><measure number="2"><barline location="right"><repeat direction="forward"/></barline></measure></part></score-partwise>')
out,a=repair_tree(root,homr_forward_repeat_convention=True);twice,b=repair_tree(out,homr_forward_repeat_convention=True)
result={'initial_production_bare_empty_forward_control_passed':not a['changes']and canonical(out)==canonical(twice),'first_changes':a['changes'],'second_changes':b['changes'],'requires_guard_before_release':True};(ROOT/'round33/bare-forward-initial-failure.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
