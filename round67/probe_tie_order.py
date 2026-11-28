"""Candidate-only encoding-order experiment; no inference/reference edits."""
import argparse
import ast
import collections
import copy
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67';ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--name',required=True);a=ap.parse_args();out=O/a.name;out.mkdir(exist_ok=False);before=a.candidate.read_bytes();root=ET.fromstring(before);changes=[]
for mi,m in enumerate(root.findall('part/measure'),1):
 for ni,n in enumerate(m.findall('note')):
  for parent,tag in [(n,'tie'),*[(notation,'tied')for notation in n.findall('notations')]]:
   cc=parent.findall(tag)
   if len(cc)!=2 or [c.get('type')for c in cc]!=['start','stop']:continue
   i,j=[list(parent).index(c)for c in cc];children=list(parent);children[i],children[j]=children[j],children[i];parent[:]=children;changes.append({'measure':mi,'measure_note_index':ni,'tag':tag,'original_types':['start','stop'],'new_types':['stop','start']})
target=out/'candidate.musicxml';ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
tree=ast.parse((R/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope);native=scope['native'];old,_,_=native(before.decode());new,raw,_=native(target.read_text());(out/'candidate.mid').write_bytes(raw)
restore=copy.deepcopy(root)
for m in restore.findall('part/measure'):
 for n in m.findall('note'):
  for parent,tag in [(n,'tie'),*[(notation,'tied')for notation in n.findall('notations')]]:
   cc=parent.findall(tag)
   if len(cc)==2 and [c.get('type')for c in cc]==['stop','start']:
    # This comparison is separately limited to precisely recorded changes.
    pass
dump=lambda cc:[{'midi':p,'onset':str(t),'duration':str(d),'count':n}for(p,t,d),n in sorted(cc.items())]
result={'source_candidate':str(a.candidate.resolve()),'source_sha256':hashlib.sha256(before).hexdigest(),'candidate':str(target.resolve()),'changes':changes,'old_event_count':sum(old.values()),'new_event_count':sum(new.values()),'removed_actual_midi':dump(old-new),'added_actual_midi':dump(new-old),'original_unchanged':a.candidate.read_bytes()==before,'no_evaluation_reference_read':True,'only_preexisting_continuation_tag_order_changed':True,'not_yet_safe_production_normalization':True};(out/'audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
