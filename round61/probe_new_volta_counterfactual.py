"""Reference-consumed diagnostic only; never an inference or success claim."""
import ast,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round61/new-work-satie';sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_document_ties import sha
seal=json.loads((O/'first-seal.json').read_text());candidate=Path(seal['candidate']);before=sha(candidate);tree=ast.parse((R/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope)
a,_,_=scope['native']((O/'evaluation-only-publisher.musicxml').read_text());rows=[]
for kind in ['discontinue','stop']:
 root=ET.parse(candidate).getroot();m=root.findall('part/measure')[-1];bar=m.find('barline[@location="right"]')
 if bar is None:bar=ET.SubElement(m,'barline',location='right')
 ET.SubElement(bar,'ending',number='2',type=kind);path=O/f'evaluation-only-terminal-ending-{kind}.musicxml';assert not path.exists();ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
 b,_,_=scope['native'](path.read_text());rows.append({'diagnostic_terminal_ending_type':kind,'expected':sum(a.values()),'observed':sum(b.values()),'matches':sum((a&b).values()),'full_equal':a==b})
result={'reference_consumed_counterfactual_not_an_automatic_solution':True,'does_not_replace_frozen_first_candidate_or_score':True,'original_candidate_unchanged':before==sha(candidate)==seal['candidate_sha256'],'actual_original_midi':json.loads((O/'first-whole-work-evaluation.json').read_text())['actual_midi'],'rows':rows,'source_code_limiter':'source_volta_close.detect only closes an interior single-system endpoint with later barlines; a terminal continuation across systems is unsupported','general_goal_complete':False}
(O/'terminal-volta-counterfactual.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
