"""Separate original-pixel crop observations for interval candidates.

The two recognition models share training lineage. Agreement is additional
source evidence, never a calibrated probability or an independence claim.
"""
import hashlib
import json
import sys
from pathlib import Path
import cv2
import numpy as np
from interval_positions import ROOT, propose, flat

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def crop_box(char, row):
    x0, _, x1, _ = char['source_glyph_proof']['box']
    return [x0-3, row['box'][1], x1+3, row['box'][3]]

def supports(entry, char, row, gray):
    if entry['row'] != row['row_id'] or entry['box'] != char['source_glyph_proof']['box']:
        return False
    if entry['crop_box'] != crop_box(char,row):
        return False
    if entry['source_sha256'] != row['spacing_view']['source_sha256']:
        return False
    x0,y0,x1,y1 = entry['crop_box']
    if min(x0,y0) < 0 or x1 > gray.shape[1] or y1 > gray.shape[0]:
        return False
    path = Path(entry['image'])
    if sha(path) != entry['image_sha256']:
        return False
    observed = cv2.imread(str(path),0)
    if observed is None or not np.array_equal(observed,gray[y0:y1,x0:x1]):
        return False
    if [r['model'] for r in entry['raw']] != ['mobile','server']:
        return False
    return all(r['texts'] == [char['text']] and len(r['scores']) == 1 and r['scores'][0] >= .9
               for r in entry['raw'])

def engines():
    sys.path.insert(0,str(ROOT/'round89'))
    from extract_lyrics import engine
    return [engine(), engine(True)]

def collect(case, rows, out, models=None):
    case, rows, out = map(Path,[case,rows,out])
    out.mkdir(parents=True,exist_ok=False)
    data = load(rows)
    source = case/'source.png'
    assert data['source']['sha256'] == sha(source)
    gray = cv2.imread(str(source),0)
    records = []
    for row in data['rows']:
        proposed, _ = propose(row,gray)
        tokens = [c for c in flat(proposed) if c.get('source_interval_position_proof')]
        for char in tokens:
            if models is None:
                models = engines()
            box = crop_box(char,row)
            x0,y0,x1,y1 = box
            assert min(x0,y0) >= 0 and x1 <= gray.shape[1] and y1 <= gray.shape[0]
            crop = gray[y0:y1,x0:x1]
            path = out/f'glyph-{len(records):03}.png'
            cv2.imwrite(str(path),crop)
            readings = []
            for label,model in zip(['mobile','server'],models):
                answer = model(crop,use_det=False,use_cls=False,use_rec=True)
                readings.append({'model':label,'texts':list(answer.txts or []),
                                 'scores':list(map(float,answer.scores or []))})
            records.append(dict(row=row['row_id'],box=char['source_glyph_proof']['box'],
                crop_box=box,image=str(path.resolve()),image_sha256=sha(path),
                source=str(source.resolve()),source_sha256=sha(source),raw=readings))
    result = dict(source_rows=str(rows.resolve()),source_rows_sha256=sha(rows),
        source_sha256=sha(source),records=records,manual_reference_used=False,
        related_models_not_statistically_independent=True)
    target = out/'evidence.json'
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return target
