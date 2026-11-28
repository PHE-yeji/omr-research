import datetime,hashlib,json,urllib.request
from pathlib import Path
import fitz
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'round20/new-work'
assert (out/'selection.json').exists()
url='https://noctavepiano.com/partitions/chopin-nocturne-op15-2/chopin-nocturne-op15-2.pdf'
pdf=out/'chopin-nocturne-op15-no2.pdf';assert not pdf.exists()
with urllib.request.urlopen(url,timeout=60)as r:data=r.read()
assert data.startswith(b'%PDF');pdf.write_bytes(data)
doc=fitz.open(pdf);last=len(doc)
record={'work':'Chopin Nocturne Op15 No2','url':url,'sha256':hashlib.sha256(data).hexdigest(),'pdf_pages':last,'selected_page':last,
 'page_selection_before_download':'last PDF page','acquired_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'license':'CC BY4.0','attribution':'Noctave edition; First Editions of Fryderyk Chopin’s Music ©2017–2021 The Fryderyk Chopin Institute (nifc.pl), chopinscores.org',
 'reference_acquired':False}
(out/'source.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(record,ensure_ascii=True,indent=2))
