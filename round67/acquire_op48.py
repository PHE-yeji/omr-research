"""Acquire only a new complex score PDF after freezing the inference stack."""
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin

import fitz
import requests

R=Path(__file__).resolve().parents[1];O=R/'round67/unseen-op48no1';O.mkdir(exist_ok=False);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();frozen=json.loads((R/'round67/stack-integrated-frozen.json').read_text());assert len(frozen)==273 and all(sha(q['path'])==q['sha256']for q in frozen)
(O/'frozen-before-acquisition.json').write_text(json.dumps(frozen,indent=2))
landing='https://noctavepiano.com/partitions/chopin-nocturne-op48-1/';response=requests.get(landing,timeout=40);response.raise_for_status();links=[urljoin(landing,p)for p in re.findall(r'''(?:href|src)=["']([^"']+)["']''',response.text)];pdfs=sorted(set(p for p in links if '.pdf'in p.lower()and'facile'not in p.lower()));references=sorted(set(p for p in links if any(s in p.lower()for s in ['.mxl','.musicxml'])and'facile'not in p.lower()));assert len(pdfs)==1,(pdfs,references)
q=requests.get(pdfs[0],timeout=45);q.raise_for_status();assert q.content.startswith(b'%PDF');pdf=O/'chopin-nocturne-op48-1-noctave.pdf';pdf.write_bytes(q.content)
with fitz.open(pdf)as doc:pages=len(doc)
assert pages==6,'Do not silently switch to the easy edition'
record={'piece':'Chopin Nocturne Op.48 No.1 full edition','publisher_page':landing,'pdf_url':pdfs[0],'pdf':str(pdf.resolve()),'pdf_sha256':sha(pdf),'pdf_bytes':len(q.content),'pages':pages,'reference_urls_recorded_not_downloaded':references,'reference_not_downloaded_or_read_before_first_prediction':True,'frozen_inputs':len(frozen),'first_prediction_not_yet_run':True,'no_reference_used_for_inference':True,'not_the_easy_arrangement':True,'new_score_claim_subject_to_prior_source_hash_audit':True};(O/'source.json').write_text(json.dumps(record,indent=2));assert all(sha(r['path'])==r['sha256']for r in frozen);print(json.dumps(record,indent=2))
