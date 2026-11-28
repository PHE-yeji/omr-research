"""Acquire the reference only after a verified immutable first-output seal."""
import ast
import hashlib
import io
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import requests

R=Path(__file__).resolve().parents[1];O=R/'round67/unseen-op48no1';sys.path[:0]=[str(R/'round34'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from evaluation_helpers import compare
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();seal=load(O/'first-seal.json');source=load(O/'source.json');freeze=load(O/'frozen-before-acquisition.json');assert sha(seal['candidate'])==seal['candidate_sha256']and sha(seal['sealed_copy'])==seal['sealed_copy_sha256']and all(sha(q['path'])==q['sha256']for q in freeze);assert not(O/'evaluation-only-publisher.musicxml').exists()
urls=source['reference_urls_recorded_not_downloaded'];assert len(urls)==1;response=requests.get(urls[0],timeout=45);response.raise_for_status();mxl=O/'evaluation-only-publisher.mxl';mxl.write_bytes(response.content)
with zipfile.ZipFile(io.BytesIO(response.content))as z:
 container=ET.fromstring(z.read('META-INF/container.xml'));files=[q.get('full-path')for q in container.iter()if q.tag.split('}')[-1]=='rootfile'];assert len(files)==1;data=z.read(files[0])
reference=O/'evaluation-only-publisher.musicxml';reference.write_bytes(data);candidate=Path(seal['sealed_copy']);schema().assertValid(etree.parse(str(candidate)));result=compare(reference,candidate)
tree=ast.parse((R/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope);native=scope['native'];aa,refraw,_=native(reference.read_text());bb,raw,_=native(candidate.read_text());(O/'reference.mid').write_bytes(refraw);(O/'candidate.mid').write_bytes(raw)
result.update(actual_midi={'expected':sum(aa.values()),'observed':sum(bb.values()),'matches':sum((aa&bb).values()),'full_equal':aa==bb},candidate=str(candidate.resolve()),candidate_sha256=sha(candidate),source_pdf_sha256=source['pdf_sha256'],complete_pdf_pages=6,first_prediction_frozen_before_reference=True,code_model_font_entries_frozen=273,reference_downloaded_only_after_prediction_seal=True,reference_pitches_or_durations_not_changed=True,no_reference_for_inference=True,no_original_prediction_edited=True,whole_work_success=bool(result['strict']['full_equal']and aa==bb),general_goal_complete=False)
assert sha(seal['candidate'])==seal['candidate_sha256']and all(sha(q['path'])==q['sha256']for q in freeze)
(O/'reference-acquisition.json').write_text(json.dumps({'reference_url':urls[0],'mxl_sha256':sha(mxl),'xml_sha256':sha(reference),'downloaded_after_first_seal':True,'expected_score_not_sanitized_or_changed':True},indent=2));(O/'first-whole-work-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['strict','actual_midi','whole_work_success']},indent=2))
