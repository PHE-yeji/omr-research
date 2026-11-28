"""Evaluation only; preserve fixed reference, previous candidates and failures."""
import ast,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round60'
sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'experimental')]
from evaluation_helpers import compare
from source_document_ties import sha
from homr_xml_boundaries import apply as boundary_apply
boundary_target=OUT/'page1-final-v2.musicxml';assert not boundary_target.exists();boundary_apply(OUT/'page1-development-v1.musicxml',boundary_target,homr_forward_repeat_convention=True)
m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());root=ET.parse(ROOT/'round59/actual-complete-schumann-v2/candidate.musicxml').getroot();part=root.find('part');part[:]=[];index=0
for row in m['pages']:
    path=boundary_target if row['page']==1 else Path(row['candidate'])
    for measure in ET.parse(path).findall('part/measure'):
        index+=1;n=copy.deepcopy(measure);n.set('number',str(index));part.append(n)
candidate=OUT/'assembled-development-v2.musicxml';assert not candidate.exists();ET.ElementTree(root).write(candidate,encoding='utf-8',xml_declaration=True)
reference=ROOT/'round47/evaluation-only-publisher.musicxml';result=compare(reference,candidate)
tree=ast.parse((ROOT/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope)
a,_,_=scope['native'](reference.read_text());b,raw,_=scope['native'](candidate.read_text());(OUT/'development-v2.mid').write_bytes(raw)
result.update(actual_midi={'expected':sum(a.values()),'observed':sum(b.values()),'matches':sum((a&b).values()),'full_equal':a==b},candidate=str(candidate),candidate_sha256=sha(candidate),post_reference_development_not_new_blind_success=True,owning_entrypoint_not_modified=True,general_goal_complete=False)
(OUT/'development-evaluation-v2.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['strict','actual_midi']},indent=2))
