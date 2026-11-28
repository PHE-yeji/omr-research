import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round40';sys.path[:0]=[str(OUT),str(ROOT/'rhythm')]
from source_mixed_clock import plan
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round39/entrypoint-final';case=run/'baseline/page-02';folder=run/'page-02';seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];context=load(folder/'source-physical-staff-plan.json')['clef_context'];start=time.time()
r=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,u,cached_seg=load(OUT/'segmentation.json'));(OUT/'plan.json').write_text(json.dumps(r,indent=2));print(json.dumps({'seconds':round(time.time()-start,2),'proposals':[{'measure':p['measure'],'count':len(p['source_rows']),'removed':p['removed_proofs'],'lengths':p['complete_stream_lengths'],'added':[r for r in p['source_rows']if r['baseline_ordinal']is None]}for p in r['proposals']],'review':r['review']},indent=2))
