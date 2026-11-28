import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round36'));from source_alternating_clock import plan
run=ROOT/'round34/unseen-new-work/first-inference';rows=[]
for page in [2,3,4]:
    start=time.time();case=run/f'baseline/page-{page:02}';folder=run/f'page-{page:02}';p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',json.loads((folder/'augmented-segmentation.json').read_text()),json.loads((folder/'beam-graph.json').read_text())['unit']);(ROOT/f'round36/page-{page:02}-plan.json').write_text(json.dumps(p,indent=2));rows.append({'page':page,'proposals':[r['measure']for r in p['proposals']],'review':p['review'],'seconds':round(time.time()-start,2)});print(json.dumps(rows[-1]),flush=True)
(ROOT/'round36/other-page-plans.json').write_text(json.dumps(rows,indent=2))
