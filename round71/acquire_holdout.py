"""Freeze the existing stack before downloading a new complete PDF only.

Reference links are recorded but their contents are not acquired here.
"""
import datetime
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin

import fitz
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'round71/unseen-prelude-op28-4'
OUT.mkdir(exist_ok=False)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen = json.loads((ROOT / 'round70/stack-final-frozen-v3.json').read_text())
assert len(frozen) == 289
assert all(sha(r['path']) == r['sha256'] for r in frozen)
(OUT / 'frozen-before-acquisition.json').write_text(json.dumps(frozen, indent=2))
landing = 'https://noctavepiano.com/partitions/chopin-prelude-op28-4/'
response = requests.get(landing, timeout=45)
response.raise_for_status()
response.encoding = 'utf-8'
links = [urljoin(landing, x) for x in re.findall(r'''(?:href|src)=["']([^"']+)["']''', response.text)]
pdfs = sorted(set(x for x in links if '.pdf' in x.lower() and 'facile' not in x.lower()))
refs = sorted(set(x for x in links if any(y in x.lower() for y in ['.mxl', '.musicxml']) and 'facile' not in x.lower()))
assert len(pdfs) == 1, pdfs
response = requests.get(pdfs[0], timeout=60)
response.raise_for_status()
assert response.content.startswith(b'%PDF')
pdf = OUT / 'chopin-prelude-op28-4-noctave.pdf'
pdf.write_bytes(response.content)
with fitz.open(pdf) as doc:
    pages = len(doc)
    title_text = doc[0].get_text()[:500]
    doc[0].get_pixmap(dpi=110).save(str(OUT / 'source-overview.png'))
record = {
    'acquired_local': datetime.datetime.now().isoformat(),
    'piece': 'Chopin Prelude Op.28 No.4, full edition',
    'publisher_page': landing, 'pdf_url': pdfs[0],
    'pdf': str(pdf), 'pdf_sha256': sha(pdf), 'pages': pages,
    'first_page_title': title_text,
    'reference_urls_recorded_not_downloaded': refs,
    'reference_not_downloaded_or_read_before_first_prediction': True,
    'no_reference_used_for_inference': True,
    'frozen_input_count': len(frozen),
    'new_score_status': 'pending prior-source audit; model training overlap unknown',
    'general_goal_complete': False,
}
(OUT / 'source.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
assert all(sha(r['path']) == r['sha256'] for r in frozen)
print(json.dumps(record, ensure_ascii=False, indent=2))
