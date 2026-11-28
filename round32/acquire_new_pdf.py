import datetime,hashlib,json
from pathlib import Path
import fitz,requests
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round32/unseen-different-engraving'
frozen=json.loads((OUT/'frozen-before-acquisition.json').read_text());assert all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'] for r in frozen)
assert not (OUT/'selection.json').exists()
selection={'work':'Scott Joplin: Maple Leaf Rag, Mutopia2011/11/13-23','selected_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'selection_rule_before_pdf_download':'entire final PDF page; infer ALL PDF pages for context','frozen_before_work_identification':True,'metadata_landings_read_before_selection':True,'source_pdf_and_reference_not_acquired_before_selection':True,'edition':'Original Mutopia LilyPond2.14.2 A4 engraving, rather than Noctave re-rendering','reference_candidate':'Noctave MusicXML derived from same Mutopia source; repeats are unfolded, equivalence must be checked after sealing inference','pretraining_exposure_unknown':True,'success_not_assumed':True}
(OUT/'selection.json').write_text(json.dumps(selection,indent=2))
url='https://www.mutopiaproject.org/ftp/JoplinS/maple/maple-a4.pdf'
r=requests.get(url,timeout=90);r.raise_for_status();assert r.content.startswith(b'%PDF-');p=OUT/'joplin-maple-leaf-rag-mutopia-a4.pdf';p.write_bytes(r.content)
with fitz.open(p) as doc:
    source={'source_url':url,'sha256':hashlib.sha256(r.content).hexdigest(),'filename':p.name,'pages':len(doc),'selected_page':len(doc),'acquired_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reference_acquired':False,'license':'Public Domain per Mutopia piece metadata','attribution':'Scott Joplin / Chris Sawer / Mutopia Project','source_metadata':doc.metadata}
    doc[-1].get_pixmap(matrix=fitz.Matrix(1.4,1.4)).save(OUT/'last-page-preview.png')
    (OUT/'source-text.json').write_text(json.dumps([page.get_text() for page in doc],indent=2))
(OUT/'source.json').write_text(json.dumps(source,indent=2));print(json.dumps(source,indent=2))
