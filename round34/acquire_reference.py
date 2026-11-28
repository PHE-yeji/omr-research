import datetime,hashlib,io,json,re,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urljoin
import requests
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round34/unseen-new-work';seal=json.loads((OUT/'all-pages-first-inference-seal.json').read_text());assert seal['all4_completed_before_any_reference_acquired']
assert all(hashlib.sha256(Path(r['candidate']).read_bytes()).hexdigest()==r['candidate_sha256']for r in seal['pages'])
assert not(OUT/'reference-intake.json').exists();started=datetime.datetime.now(datetime.timezone.utc).isoformat();assert started>seal['sealed_utc']
landing='https://noctavepiano.com/en/sheet-music/mendelssohn-romance-op19-1/';r=requests.get(landing,timeout=60);r.raise_for_status();links=re.findall(r'href=[\"\']([^\"\']+\.mxl)[\"\']',r.text);assert len(set(links))==1;url=urljoin(landing,links[0]);r=requests.get(url,timeout=90);r.raise_for_status();(OUT/'evaluation-only-publisher.mxl').write_bytes(r.content)
with zipfile.ZipFile(io.BytesIO(r.content))as z:
    container=ET.fromstring(z.read('META-INF/container.xml'));name=next(n.get('full-path')for n in container.iter()if n.tag.endswith('rootfile'));xml=z.read(name);assert ET.fromstring(xml).tag=='score-partwise'
(OUT/'evaluation-only-publisher.musicxml').write_bytes(xml)
record={'acquisition_started_utc':started,'all_pages_sealed_utc':seal['sealed_utc'],'reference_acquired_after_all_inference_sealed':True,'url':url,'musicxml_sha256':hashlib.sha256(xml).hexdigest(),'license':'CC BY4.0, Noctave edition based on hmscomp/CC0/PDMX with editorial revisions','reference_for_evaluation_only':True,'primary_before_pdf_rule_unchanged':True,'supplement_all_pages_chosen_after_source_before_reference':True}
(OUT/'reference-intake.json').write_text(json.dumps(record,indent=2));source=json.loads((OUT/'source.json').read_text());source.update(reference_acquired=True,reference_acquired_after_first_inference=True);(OUT/'source.json').write_text(json.dumps(source,indent=2));print(json.dumps(record,indent=2))
