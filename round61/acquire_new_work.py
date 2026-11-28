"""Acquire PDF only after the integrated stack was frozen. Do not read reference."""
import datetime,hashlib,json,re
from pathlib import Path
import fitz,requests
R=Path(__file__).resolve().parents[1];O=R/'round61/new-work-satie';O.mkdir(exist_ok=False);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
freeze=json.loads((R/'round61/stack-integrated-frozen.json').read_text());assert len(freeze)==252 and all(sha(q['path'])==q['sha256']for q in freeze)
(O/'frozen-before-acquisition.json').write_text(json.dumps(freeze,indent=2))
landing='https://noctavepiano.com/partitions/satie-gymnopedie-1/';url=landing+'satie-gymnopedie-1.pdf';ref=landing+'satie-gymnopedie-1.mxl'
response=requests.get(url,timeout=45);response.raise_for_status();assert response.content.startswith(b'%PDF');pdf=O/'satie-gymnopedie-1-noctave.pdf';pdf.write_bytes(response.content)
with fitz.open(pdf)as d:
 assert len(d)==2;metadata=d.metadata;pages=len(d);d[0].get_pixmap(matrix=fitz.Matrix(1,1)).save(O/'page1-preview.png');d[-1].get_pixmap(matrix=fitz.Matrix(1,1)).save(O/'last-page-preview.png')
record={'work':'Erik Satie Gymnopedie No1, Noctave/Mutopia edition','publisher_landing':landing,'pdf_url':url,'pdf':str(pdf),'sha256':sha(pdf),'pages':pages,'acquired_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reference_acquired':False,'evaluation_reference_url_not_fetched':ref,'all_pages_preselected':True,'stack_frozen_before_work_selection':True,'all252_hashes_unchanged':True,'no_tuning_or_work_specific_patch_permitted_for_first_test':True,'known_training_data_overlap_not_established':True,'free_cadenza_present_not_claimed':True,'license':'CC0 1.0 per publisher landing and PDF notice','metadata':metadata}
(O/'source.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
