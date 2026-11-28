import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round53'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_stem_chord_clock import plan
case=ROOT/'round52/actual-complete-schumann-v3/baseline/page-01';folder=ROOT/'round52/actual-complete-schumann-v3/page-01/page-01';current=ROOT/'round52/actual-complete-schumann-v3/page-01/complete-lane.musicxml';start=time.time();p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',json.loads((folder/'augmented-segmentation.json').read_text()),json.loads((folder/'beam-graph.json').read_text())['unit'],current);(ROOT/'round53/stem-chord-plan-v2.json').write_text(json.dumps(p,indent=2));print(json.dumps({'seconds':time.time()-start,'proposals':[{'measure':p['measure'],'notes':len(p['source_rows']),'residual':p['residual_binding_model_ordinals'],'streams':[{'staff':s['staff'],'voice':s['voice'],'events':[(a['onset'],a['duration'],a['heads'],a['rest'])for a in s['attacks']]}for s in p['source_streams']]}for p in p['proposals']],'reviews':p['review']},indent=2))

