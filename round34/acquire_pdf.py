import datetime,hashlib,json,re
from pathlib import Path
from urllib.parse import urljoin
import fitz,requests
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round34/unseen-new-work';rows=json.loads((OUT/'frozen-before-acquisition.json').read_text());assert all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in rows)
assert not(OUT/'selection.json').exists()
record={'work':'Mendelssohn Song without Words in E major Op19No1, Noctave/PDMX edition','selected_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'selection_rule_before_pdf_download':'Entire final page; infer every original PDF page for context. No success presupposed.','frozen_before_work_search':True,'metadata_landing_read_before_selection':True,'source_pdf_not_acquired_before_selection':True,'evaluation_musicxml_not_acquired':True,'source_edition':'Noctave edition, based on hmscomp MuseScore4889297/PDMX with Breitkopf scan editorial corrections. Use its paired final edition reference only after inference seal.','new_composer_not_developed_in_current_experiment':True,'engraving_differs_from_previous_original_Mutopia_Joplin':True,'pretraining_exposure_unknown':True}
(OUT/'selection.json').write_text(json.dumps(record,indent=2))
landing='https://noctavepiano.com/en/sheet-music/mendelssohn-romance-op19-1/';r=requests.get(landing,timeout=60);r.raise_for_status();urls=re.findall(r'href=[\"\']([^\"\']+\.pdf)[\"\']',r.text);assert len(set(urls))==1;url=urljoin(landing,urls[0]);r=requests.get(url,timeout=90);r.raise_for_status();assert r.content.startswith(b'%PDF-');filename='mendelssohn-op19no1-noctave.pdf';p=OUT/filename;p.write_bytes(r.content)
with fitz.open(p)as doc:
    source={'filename':filename,'source_url':url,'sha256':hashlib.sha256(r.content).hexdigest(),'pages':len(doc),'selected_page':len(doc),'acquired_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reference_acquired':False,'license':'CC BY4.0 per publisher landing and PDF','attribution':'Noctave, d’après la saisie MuseScore de hmscomp (CC0) / jeu de données PDMX, CC BY4.0','metadata':doc.metadata}
    doc[-1].get_pixmap(matrix=fitz.Matrix(1.4,1.4)).save(OUT/'last-page-preview.png');(OUT/'source-text.json').write_text(json.dumps([p.get_text()for p in doc],indent=2))
(OUT/'source.json').write_text(json.dumps(source,indent=2));print(json.dumps(source,indent=2))
