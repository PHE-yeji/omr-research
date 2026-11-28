"""Evaluation-only intake, forbidden until the entire inference is sealed."""
import datetime,hashlib,io,json,re,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urljoin
import requests
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round32/unseen-different-engraving'
frozen=json.loads((OUT/'first-inference-frozen-result.json').read_text());candidate=Path(frozen['candidate'])
assert frozen['all_frozen_files_unchanged'] and hashlib.sha256(candidate.read_bytes()).hexdigest()==frozen['candidate_sha256']
assert not (OUT/'reference-intake.json').exists()
started=datetime.datetime.now(datetime.timezone.utc).isoformat();assert started>frozen['completed_utc']
landing='https://noctavepiano.com/en/sheet-music/joplin-maple-leaf-rag/'
page=requests.get(landing,timeout=60);page.raise_for_status()
links=re.findall(r'href=[\"\']([^\"\']+\.mxl)[\"\']',page.text)
assert len(set(links))==1,links
url=urljoin(landing,links[0]);r=requests.get(url,timeout=60);r.raise_for_status()
(OUT/'evaluation-only-publisher.mxl').write_bytes(r.content)
with zipfile.ZipFile(io.BytesIO(r.content)) as z:
    container=ET.fromstring(z.read('META-INF/container.xml'));entry=next(n.get('full-path') for n in container.iter() if n.tag.endswith('rootfile'))
    xml=z.read(entry);assert ET.fromstring(xml).tag=='score-partwise'
(OUT/'evaluation-only-publisher.musicxml').write_bytes(xml)
metadata_url='https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=23'
page=requests.get(metadata_url,timeout=60);page.raise_for_status()
ly_links=re.findall(r'href=[\"\']([^\"\']+\.ly)[\"\']',page.text);assert ly_links
ly_url=urljoin(metadata_url,ly_links[0]);rly=requests.get(ly_url,timeout=60);rly.raise_for_status();(OUT/'evaluation-only-original.ly').write_bytes(rly.content)
record={'acquisition_started_utc':started,'first_inference_completed_utc':frozen['completed_utc'],'reference_acquired_after_entire_inference_sealed':True,'candidate_sha256':frozen['candidate_sha256'],'reference_url':url,'reference_musicxml_sha256':hashlib.sha256(xml).hexdigest(),'reference_license':'CC BY4.0 per Noctave landing page; derived from Mutopia public-domain source','original_lilypond_url':ly_url,'original_lilypond_sha256':hashlib.sha256(rly.content).hexdigest(),'reference_edition_equivalence_verified':False,'references_for_evaluation_only':True}
(OUT/'reference-intake.json').write_text(json.dumps(record,indent=2));source=json.loads((OUT/'source.json').read_text());source.update(reference_acquired=True,reference_acquired_after_first_inference=True);(OUT/'source.json').write_text(json.dumps(source,indent=2));print(json.dumps(record,indent=2))
