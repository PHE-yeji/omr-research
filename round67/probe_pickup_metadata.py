"""Evaluation-only counterfactual, not a source-supported pickup inference."""
import ast
import json
import xml.etree.ElementTree as ET
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67/pickup-metadata-research';O.mkdir(exist_ok=False);candidate=R/'round67/cached-complete-schumann/candidate.musicxml';reference=R/'round47/evaluation-only-publisher.musicxml';root=ET.parse(candidate).getroot();root.find('part/measure').set('implicit','yes');target=O/'implicit-first-measure.musicxml';ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
tree=ast.parse((R/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope);native=scope['native'];a,_,_=native(reference.read_text());b,_,_=native(candidate.read_text());c,raw,_=native(target.read_text());(O/'candidate.mid').write_bytes(raw);dump=lambda cc:[{'midi':p,'onset':str(t),'duration':str(d),'count':n}for(p,t,d),n in sorted(cc.items(),key=lambda q:q[0][1])[:12]]
out={'old_matches':sum((a&b).values()),'new_matches':sum((a&c).values()),'expected':sum(a.values()),'observed':sum(c.values()),'actual_midi_unchanged':b==c,'reference_first_events':dump(a),'old_first_events':dump(b),'new_first_events':dump(c),'research_not_implemented_or_counted_as_correction':True,'does_not_establish_source_pickup_ownership':True};(O/'evaluation.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
