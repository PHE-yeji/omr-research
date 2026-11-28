"""Render every provisional lyric candidate; record all importer diagnostics."""
import hashlib
import json
import time
from pathlib import Path

import verovio

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'round72/lyric-render-expanded-v1'
OUT.mkdir(exist_ok=False)
load = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
results = []
for row in load(ROOT/'round72/lyric-candidates-expanded-v1/results.json')['pages']:
    folder = OUT/row['work']/f'page-{row["page"]:02}'
    folder.mkdir(parents=True)
    start = time.perf_counter()
    tk = verovio.toolkit()
    tk.setOptions({'inputFrom':'musicxml','pageWidth':2100,'pageHeight':2970,
                   'scale':35,'adjustPageHeight':True,'breaks':'auto',
                   'header':'none','footer':'none','font':'Leipzig'})
    source = Path(row['candidate'])
    assert sha(source)==row['candidate_sha256']
    ok = tk.loadData(source.read_text(encoding='utf-8'))
    files = []
    if ok:
        for page in range(1,tk.getPageCount()+1):
            svg = tk.renderToSVG(page)
            target = folder/f'layout-{page:02}.svg'
            target.write_text(svg,encoding='utf-8')
            files.append({'path':str(target.resolve()),'sha256':sha(target)})
    item = {'work':row['work'],'page':row['page'],'loaded':bool(ok),
            'rendered_pages':len(files),'files':files,'log':tk.getLog(),
            'seconds':round(time.perf_counter()-start,2),'visual_accuracy_verified':False,
            'source_candidate':str(source),'source_candidate_sha256':sha(source)}
    results.append(item)
    (folder/'audit.json').write_text(json.dumps(item,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'progress.json').write_text(json.dumps(results,indent=2))
    print(json.dumps({k:v for k,v in item.items()if k not in ['files','log','source_candidate','source_candidate_sha256']}),flush=True)
(OUT/'results.json').write_text(json.dumps({'pages':results,'expected':28,
    'attempted':len(results),'rendering_does_not_prove_accuracy':True},indent=2))
