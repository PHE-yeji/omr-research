"""Acquire only the selected source PDF; do not acquire evaluation reference."""
import hashlib,json,urllib.request
from pathlib import Path
import fitz
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round28/unseen-op62';assert (OUT/'selection.json').exists();target=OUT/'chopin-nocturne-op62-1.pdf';assert not target.exists()
url='https://noctavepiano.com/partitions/chopin-nocturne-op62-1/chopin-nocturne-op62-1.pdf'
request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (local score recognition research)'})
with urllib.request.urlopen(request,timeout=45)as response:data=response.read();resolved=response.url
assert data.startswith(b'%PDF-'),data[:80];target.write_bytes(data);doc=fitz.open(target);count=len(doc);metadata=doc.metadata
result={'work':'Chopin Nocturne Op62 No1','source_url':url,'resolved_url':resolved,'sha256':hashlib.sha256(data).hexdigest(),'pdf_pages':count,'selected_page':count,'page_selection_rule':'last PDF page fixed before acquisition','pdf_metadata':metadata,'reference_acquired':False,'license_not_yet_verified':True};(OUT/'source.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
