"""Acquire evaluation reference only after frozen inference is terminal."""
import datetime,hashlib,json,urllib.request,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round28/unseen-op62';done=json.loads((OUT/'first-inference-frozen-result.json').read_text());assert done['all_frozen_files_unchanged'];candidate=Path(done['candidate']);assert hashlib.sha256(candidate.read_bytes()).hexdigest()==done['candidate_sha256'];target=OUT/'evaluation-only-publisher.mxl';assert not target.exists()
url='https://noctavepiano.com/partitions/chopin-nocturne-op62-1/chopin-nocturne-op62-1.mxl';request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (local score recognition evaluation)'})
with urllib.request.urlopen(request,timeout=45)as response:data=response.read()
assert data[:2]==b'PK';target.write_bytes(data)
with zipfile.ZipFile(target)as z:
    names=[n for n in z.namelist()if n.endswith('.xml')and not n.startswith('META-INF/')];assert len(names)==1;xml=z.read(names[0]);(OUT/'evaluation-only-publisher.musicxml').write_bytes(xml)
result={'url':url,'acquired_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'after_first_inference_completed':True,'first_inference_completed_utc':done['completed_utc'],'sha256':hashlib.sha256(data).hexdigest(),'reference_used_by_inference':False,'xml_sha256':hashlib.sha256(xml).hexdigest()};(OUT/'reference-intake.json').write_text(json.dumps(result,indent=2));source=json.loads((OUT/'source.json').read_text());source.update(license_not_yet_verified=False,license='CC BY4.0 confirmed in PDF source-page text',attribution='Noctave edition; NIFC / chopinscores.org; Chopin composition public domain',reference_acquired=True,reference_acquired_after_first_inference=True);(OUT/'source.json').write_text(json.dumps(source,indent=2));print(json.dumps(result,indent=2))
