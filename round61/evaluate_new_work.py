"""Read the publisher reference only after first-result sealing; never tune."""
import ast,datetime,hashlib,io,json,sys,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
import requests
R=Path(__file__).resolve().parents[1];O=R/'round61/new-work-satie';sys.path[:0]=[str(R/'round34'),str(R/'rhythm'),str(R/'scripts')]
from evaluation_helpers import compare
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
seal=json.loads((O/'first-seal.json').read_text());candidate=Path(seal['candidate']);assert sha(candidate)==seal['candidate_sha256']and not seal['reference_acquired_before_seal']
freeze=json.loads((O/'frozen-before-acquisition.json').read_text());assert len(freeze)==252 and all(sha(q['path'])==q['sha256']for q in freeze)
source=json.loads((O/'source.json').read_text());url=source['evaluation_reference_url_not_fetched'];path=O/'evaluation-only-publisher.mxl';reference=O/'evaluation-only-publisher.musicxml';assert not path.exists()and not reference.exists()
response=requests.get(url,timeout=45);response.raise_for_status();path.write_bytes(response.content)
with zipfile.ZipFile(io.BytesIO(response.content))as z:
 container=ET.fromstring(z.read('META-INF/container.xml'));name=next(n.get('full-path')for n in container.iter()if n.tag.split('}')[-1]=='rootfile');reference.write_bytes(z.read(name))
intake={'acquired_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'after_seal':str(O/'first-seal.json'),'source_url':url,'sha256':sha(path),'xml_sha256':sha(reference),'inference_not_rerun_or_changed':True};(O/'reference-acquisition.json').write_text(json.dumps(intake,indent=2))
result=compare(reference,candidate)
tree=ast.parse((R/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope)
a,raw,_=scope['native'](reference.read_text());b,observed,_=scope['native'](candidate.read_text());(O/'evaluation-reference.mid').write_bytes(raw);(O/'evaluation-first-candidate.mid').write_bytes(observed)
result.update(work=source['work'],first_frozen_complete_work_test=True,all_original_pdf_pages_inferred=2,no_postselection_tuning=True,reference_acquired_after_seal=True,known_training_data_overlap_not_established=True,all252frozen_hashes_unchanged=all(sha(q['path'])==q['sha256']for q in freeze),candidate=str(candidate),candidate_sha256=sha(candidate),reference_sha256=sha(reference),actual_midi={'expected':sum(a.values()),'observed':sum(b.values()),'matches':sum((a&b).values()),'full_equal':a==b},free_cadenza_present_not_claimed=True,general_goal_complete=False)
assert sha(candidate)==seal['candidate_sha256']and all(sha(q['candidate'])==q['sha256']for q in seal['pages'])and result['all252frozen_hashes_unchanged']
(O/'first-whole-work-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['work','strict','actual_midi','first_frozen_complete_work_test','all252frozen_hashes_unchanged']},indent=2))
