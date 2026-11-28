import json,cv2
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for r in json.loads((ROOT/'round11/op53-resumed-pages.json').read_text()):
    a=json.loads(Path(r['candidate']).with_suffix('.source-accidentals-audit.json').read_text())
    if not a['changes']:continue
    gray=cv2.imread(str(ROOT/'round11/op53-full-entrypoint/baseline'/f'page-{r["page"]:02}'/'source.png'),0)
    for i,c in enumerate(a['changes']):
        x,y=c['head_center'];u=c['unit'];crop=gray[max(0,round(y-4*u)):round(y+4*u),max(0,round(x-5*u)):round(x+3*u)]
        cv2.imwrite(str(ROOT/'round11/probe'/f'op53-{r["page"]:02}-change{i}.png'),cv2.resize(crop,None,fx=2,fy=2))
        print(r['page'],c['glyph']['box'])
