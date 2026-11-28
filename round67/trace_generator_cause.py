"""Record the local owning generator's continuation-order cause, read-only."""
import hashlib
import inspect
import json
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67';path=R.parent/'homr/homr/music_xml_generator.py';s=path.read_text();start=s.index('def add_tie(');end=s.index('\n\ndef convert_ties(',start);out={'source_file':str(path.resolve()),'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'function':s[start:end],'source_not_modified':True,'cause':'add_tie always inserts after duration and at beginning of notations. Converting the next outgoing link of a continuation inserts a new start before its existing stop.','owning_experimental_repair':'Reorder only preexisting verified continuation stop/start children after final document assembly, preserving all original model/code inputs.','spec_reference':'https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/tied/','standard_requires_musical_stop_then_start_order':True};(O/'generator-tie-order-cause.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items()if k!='function'},indent=2))
