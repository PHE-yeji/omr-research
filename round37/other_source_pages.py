import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round37'));from source_physical_staff import plan
run=ROOT/'round36/entrypoint-final';rows=[]
for page in [1,2,3]:
    start=time.time();case=run/f'baseline/page-{page:02}';folder=run/f'page-{page:02}';p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',json.loads((folder/'augmented-segmentation.json').read_text()),json.loads((folder/'beam-graph.json').read_text())['unit']);(ROOT/f'round37/page-{page:02}-plan.json').write_text(json.dumps(p,indent=2));row={'page':page,'proposals':[{'ordinal':r['ordinal'],'measure':r['measure'],'old':r['old_staff'],'new':r['new_staff']}for r in p['proposals']],'review':p['review'],'seconds':round(time.time()-start,2)};rows.append(row);print(json.dumps(row),flush=True)
(ROOT/'round37/other-source-pages.json').write_text(json.dumps(rows,indent=2))
