"""Seal every completed original page before acquiring any evaluation reference."""
import datetime,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round34/unseen-new-work';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=json.loads((OUT/'source.json').read_text());assert not source['reference_acquired'];assert not(OUT/'reference-intake.json').exists()
primary=json.loads((OUT/'first-inference-frozen-result.json').read_text());assert sha(primary['candidate'])==primary['candidate_sha256']
frozen=json.loads((OUT/'frozen-before-acquisition.json').read_text());assert all(sha(r['path'])==r['sha256']for r in frozen)
manifest=json.loads((OUT/'first-inference/manifest.json').read_text());assert len(manifest['pages'])==source['pages']==4 and manifest['homr_xml_boundaries_enabled']
records=[]
for page,row in enumerate(manifest['pages'],1):
    assert Path(row['case']).name==f'page-{page:02}'
    assert sha(row['candidate'])==row['candidate_sha256']
    records.append({'page':page,'candidate':row['candidate'],'candidate_sha256':sha(row['candidate']),'source_case':row['case'],'boundary_audit':row['xml_boundary_audit']})
result={'sealed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'all4_completed_before_any_reference_acquired':True,'all141_files_unchanged':True,'primary_page_unchanged':True,'pages':records}
target=OUT/'all-pages-first-inference-seal.json';assert not target.exists();target.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
