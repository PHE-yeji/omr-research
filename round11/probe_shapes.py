import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from accidental_shapes import candidates
probe=json.loads((ROOT/'round11/probe/all-matched-glyphs.json').read_text());unit=probe['unit']
gray=cv2.imread(str(ROOT/'round10/schubert-independent-test/baseline/page-01/source.png'),0)
rows=[]
for row in probe['rows']:
    if row['glyph']['kind']in ['none','unknown']:continue
    cc=candidates(gray,row['center'],unit)
    rr={k:row[k]for k in ['ordinal','measure','staff','onset','step','alter','octave','center','head_id']};rr.update(cnn=row['glyph']['kind'],candidates=cc);rows.append(rr)
(ROOT/'round11/probe/shapes.json').write_text(json.dumps(rows,indent=2))
print(json.dumps([r for r in rows if r['staff']=='1'and r['measure']in[5,13]],indent=2))
