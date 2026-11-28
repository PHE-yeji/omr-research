"""Seal a complete first prediction before any reference score acquisition."""
import hashlib
import json
import shutil
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67/unseen-op48no1';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();m=load(O/'first-inference/manifest.json');source=load(O/'source.json');freeze=load(O/'frozen-before-acquisition.json');candidate=Path(m['candidate']);seal=O/'first-seal.json';assert not seal.exists()
assert m['complete_pdf_pages']==len(m['pages'])==source['pages']==6
assert sha(candidate)==m['candidate_sha256']and m['source_sha256']==source['pdf_sha256']
assert len(freeze)==273 and all(sha(q['path'])==q['sha256']for q in freeze)
assert {q['path']:q['sha256']for q in freeze}=={q['path']:q['sha256']for q in load(O/'first-inference/frozen-inputs.json')}
assert not list(O.glob('evaluation-only*'))and source['reference_not_downloaded_or_read_before_first_prediction']
rows=[]
for q in m['pages']:
 p=Path(q['candidate']);case=Path(q['case']);assert sha(p)==q['candidate_sha256'];inputs=[case/'source.png',case/'source.musicxml',case/'tokens.json',Path(q['candidate_before_complete_lane'])];rows.append({'page':q['page'],'candidate':str(p),'sha256':sha(p),'original_inputs':[{'path':str(s),'sha256':sha(s)}for s in inputs]})
sealed=O/'sealed-first-assembled.musicxml';assert not sealed.exists();shutil.copy2(candidate,sealed)
record={'candidate':str(candidate),'candidate_sha256':sha(candidate),'sealed_copy':str(sealed.resolve()),'sealed_copy_sha256':sha(sealed),'source_pdf_sha256':source['pdf_sha256'],'pages':rows,'frozen_code_model_font_entries':273,'all_frozen_inputs_unchanged':True,'reference_unread_until_after_this_seal':True,'first_prediction_complete_before_reference':True,'general_goal_complete':False};seal.write_text(json.dumps(record,indent=2));print('Sealed original complete six-page first prediction')
