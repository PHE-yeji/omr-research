import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_recovered_chord_clock import plan
from source_recovered_chord_export import apply
from source_counterstem_export import semantic
O=R/'round64';base=json.loads((O/'page1-plan-v1.json').read_text());candidate=Path(base['candidate']);args={k:Path(v)for k,v in base['inference_inputs'].items()};p=plan(**args,candidate=candidate);out=O/'owning63-disabled-control.musicxml';assert not out.exists();z=apply(p,candidate,out);(O/'owning63-disabled-control.json').write_text(json.dumps(z,indent=2));print('old changes',z['changes'],'samebytes',out.read_bytes()==(O/'controls-0-v1/disabled.musicxml').read_bytes(),'olddevelopmentsemantic',semantic(ET.parse(out).getroot())==semantic(ET.parse(R/'round63/page1-development-v6.musicxml').getroot()))
