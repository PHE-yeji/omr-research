"""Original local glyph crops only; diagnostic OCR, no expected text input."""
import json
import sys
from pathlib import Path
import cv2
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round77'),str(ROOT/'round76'),str(ROOT/'round75'),str(ROOT/'round72'),str(ROOT/'scripts')]
from source_glyph_groups import glyph_groups
from source_lyric_spacing import engine
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
out=ROOT/'round82/isolated-lyric-probe-v1';out.mkdir(exist_ok=False)
source=ROOT/'round72/pages/jiewo/page-05/source.png';gray=cv2.imread(str(source),0)
row=next(r for r in load(ROOT/'round78/tight-rows-v2/jiewo/page-05/rows.json')['rows']if r['staff_index']==7)
dark=np.where(gray<100,gray,255).astype(np.uint8);groups=glyph_groups(dark,row);records=[]
for g in groups:
    if not 550<g['x']<810:continue
    h=row['bottom']-row['top'];box=[max(0,round(g['box'][0]-.12*h)),max(0,round(row['top']-.12*h)),min(gray.shape[1],round(g['box'][2]+.12*h)),min(gray.shape[0],round(row['bottom']+.12*h))]
    x0,y0,x1,y1=box;views=[]
    for i,factor in enumerate([.2,.5]):
        pad=round(factor*h);view=cv2.copyMakeBorder(gray[y0:y1,x0:x1],pad,pad,pad,pad,cv2.BORDER_CONSTANT,value=255);file=out/f'char-{g["x"]:.1f}-{i}.png';cv2.imwrite(str(file),view)
        answer=engine()(view,use_det=False,use_cls=False,use_rec=True);views.append({'source_box':box,'white_padding':pad,'view':str(file),'texts':list(answer.txts or []),'scores':list(map(float,answer.scores))})
    records.append({'glyph':g,'views':views});print(g['x'],[(v['texts'],v['scores'])for v in views],flush=True)
(out/'results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
