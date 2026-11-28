import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';sys.path[:0]=[str(OUT),str(ROOT/'rhythm')]
from source_paired_clock import plan
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round41/entrypoint-final';case=run/'baseline/page-03';folder=run/'page-03';start=time.time();r=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',load(folder/'augmented-segmentation.json'),load(folder/'beam-graph.json')['unit']);(OUT/'plan.json').write_text(json.dumps(r,indent=2));print(json.dumps({'seconds':round(time.time()-start,2),'proposals':[{'measure':p['measure'],'changed':p['changed_note_ordinals'],'lengths':p['complete_stream_lengths'],'clefs':p['source_clef_events'],'omitted_rests':p['omitted_generator_rests']}for p in r['proposals']],'review':r['review']},indent=2))
