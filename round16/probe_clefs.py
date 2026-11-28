"""Inspect actual token-local source glyphs without reference pitch data."""
import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_cadenza import tokens_with_context
from octave_lines import staff_lines
out=ROOT/'round16/clef-probes';out.mkdir(exist_ok=True)
cases=[('rhapsody',ROOT/'round5/rhapsody-test/baseline/page-05',ROOT/'round5/rhapsody-test/page-05/augmented-segmentation.json'),('op45',ROOT/'round14/op45-independent-test/baseline/page-04',ROOT/'round15/runner-op45-final/page-04/augmented-segmentation.json'),('op53',ROOT/'round11/op53-full-baseline/page-04',None)]
rows=[]
for name,c,sp in cases:
    if sp is None or not c.exists():continue
    s=json.loads(sp.read_text());gray=cv2.imread(str(c/'source.png'),0)
    for t in tokens_with_context(json.loads((c/'tokens.json').read_text()),s['staffs']):
        if not t['rhythm'].startswith('clef_') or t['image_coordinates'] is None or t['staff_index'] is None:continue
        x,y=t['image_coordinates'];si=t['staff_index'];ys=staff_lines(s['staffs'][si],x);u=float(np.mean(np.diff(ys)))
        box=[max(0,round(x-3*u)),max(0,round(ys[0]-3*u)),min(gray.shape[1],round(x+3*u)),min(gray.shape[0],round(ys[-1]+3*u))]
        file=out/f'{name}-{t["token_index"]}-{t["rhythm"]}.png';cv2.imwrite(str(file),gray[box[1]:box[3],box[0]:box[2]])
        rows.append({'case':name,'token':t,'unit':u,'staff_lines':ys,'crop_box':box,'crop':str(file)})
(out/'probes.json').write_text(json.dumps(rows,indent=2))
print(json.dumps([{'case':r['case'],'token':r['token']['token_index'],'rhythm':r['token']['rhythm'],'point':r['token']['image_coordinates'],'unit':r['unit']} for r in rows],indent=2))
