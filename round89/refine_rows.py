"""Apply the discrete-pixel text check to preserved current OCR evidence."""
import copy
import json
from pathlib import Path

import cv2

from literal_one import annotate
from source_lyrics import sha


def refine(rows_path, target):
    rows_path, target = Path(rows_path), Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ValueError('Preserve previous OCR rows in a separate output file')
    data = json.loads(rows_path.read_text(encoding='utf-8'))
    image = Path(data['source']['image'])
    assert sha(image) == data['source']['sha256']
    gray = cv2.imread(str(image), 0)
    result = copy.deepcopy(data)
    changed = []
    for i, row in enumerate(data['rows']):
        view = row.get('server_view', {}).get('view')
        if not view:
            continue
        server_path = Path(view).parent / 'row.json'
        other = json.loads(server_path.read_text(encoding='utf-8'))
        updated = annotate(row, other, gray)
        old = [c for s in row['segments'] for c in s['characters']]
        new = [c for s in updated['segments'] for c in s['characters']]
        assert len(old) == len(new)
        for a, b in zip(old, new):
            assert all(a.get(k) == b.get(k) for k in ['text', 'box', 'confidence'])
            if a.get('source_horizontal_text_support') != b.get('source_horizontal_text_support'):
                changed.append({'row': i, 'text': b['text'], 'source_box': b['source_glyph_proof']['box'],
                                'added_proof': b['source_horizontal_text_support']})
        result['rows'][i] = updated
    result['pixel_height_refinement'] = {'source_rows': str(rows_path.resolve()),
        'source_rows_sha256': sha(rows_path), 'only_added_source_proof_no_text_box_score_changes': True,
        'changes': changed}
    assert sha(image) == data['source']['sha256']
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return changed
