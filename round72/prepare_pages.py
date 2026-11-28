"""Render immutable 300-dpi source images for all supplied pages."""
import hashlib
import json
from pathlib import Path
import fitz

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'round72'
manifest = json.loads((OUT/'source-inventory.json').read_text(encoding='utf-8'))
rows = []
for work in manifest['works']:
    with fitz.open(work['local_copy']) as doc:
        for i, page in enumerate(doc, 1):
            folder = OUT/'pages'/work['slug']/f'page-{i:02}'
            folder.mkdir(parents=True, exist_ok=False)
            image = folder/'source.png'
            page.get_pixmap(dpi=300, colorspace=fitz.csGRAY).save(image)
            rows.append({'work':work['slug'], 'page':i, 'image':str(image),
                         'sha256':hashlib.sha256(image.read_bytes()).hexdigest(), 'dpi':300})
assert len(rows)==28
(OUT/'page-inputs.json').write_text(json.dumps(rows, indent=2))
print('Prepared', len(rows), 'source pages', flush=True)
