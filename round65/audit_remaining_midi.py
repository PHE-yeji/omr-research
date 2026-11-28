"""Read-only evaluation diagnostic; never used by any inference pass."""
import ast
import json
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round65'
tree=ast.parse((R/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope)
native=scope['native'];reference=R/'round61/new-work-satie/evaluation-only-publisher.musicxml';candidate=O/'actual-complete-satie/candidate.musicxml';a,_,_=native(reference.read_text());b,_,_=native(candidate.read_text())
dump=lambda cc:[{'midi':pitch,'onset':str(onset),'duration':str(duration),'count':count}for(pitch,onset,duration),count in sorted(cc.items())]
out={'expected':sum(a.values()),'observed':sum(b.values()),'matches':sum((a&b).values()),'missing':dump(a-b),'extra':dump(b-a),'reference_for_diagnosis_only':True,'candidate_not_modified':True,'not_a_pitch_or_tie_correction':True};(O/'remaining-midi-diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
