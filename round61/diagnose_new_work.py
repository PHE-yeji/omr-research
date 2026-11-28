"""Read-only post-test failure diagnosis. No tuning or candidate replacement."""
import ast,collections,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round61/new-work-satie';sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_document_ties import sha
seal=json.loads((O/'first-seal.json').read_text());paths={'reference':O/'evaluation-only-publisher.musicxml','first_candidate':Path(seal['candidate'])};evaluation=json.loads((O/'first-whole-work-evaluation.json').read_text());tree=ast.parse((R/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope)
records={};counters={}
for label,path in paths.items():
 before=sha(path);root=ET.parse(path).getroot();barlines=[];ties=collections.Counter();counts=[]
 for mi,m in enumerate(root.findall('part/measure'),1):
  for b in m.findall('barline'):
   if b.find('repeat')is not None or b.find('ending')is not None:barlines.append({'measure':mi,'label':m.get('number'),'barline':ET.tostring(b,encoding='unicode')})
  for n in m.findall('note'):
   for t in n.findall('tie'):ties[t.get('type')]+=1
  for b in m.findall('barline'):
   for q in list(b):
    if q.tag in ['repeat','ending']:b.remove(q)
 raw=ET.tostring(root,encoding='unicode');counters[label],_,_=scope['native'](raw);(O/(label+'-no-repeat-diagnostic.musicxml')).write_text(raw)
 records[label]={'source_sha256':before,'barlines':barlines,'tie_counts':dict(ties),'no_repeat_actual_events':sum(counters[label].values()),'original_unchanged':sha(path)==before}
a,b=counters.values();result={'reference_evaluation_only':True,'candidate_unchanged':sha(paths['first_candidate'])==seal['candidate_sha256'],'no_tuning_or_reinference':True,'diagnostic_does_not_replace_original_scores':True,'failed_bars':[q for q in evaluation['rows']if not q['strict_complete']],'records':records,'without_repeats_diagnostic_actual_midi':{'expected':sum(a.values()),'observed':sum(b.values()),'matches':sum((a&b).values()),'full_equal':a==b},'original_actual_midi':evaluation['actual_midi'],'general_goal_complete':False}
(O/'first-failure-diagnosis.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
