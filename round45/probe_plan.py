import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round45';sys.path[:0]=[str(OUT),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_counterstem_clock import plan
load=lambda p:json.loads(Path(p).read_text());d=load(OUT/'initial-source14-inventory.json');seg=load(d['segmentation']);start=time.time();r=plan(d['image'],d['primary'],d['tokens'],seg,d['unit'],ROOT/'round44/entrypoint-final/page-01/source.candidate.musicxml');(OUT/'rest-allowed-diagnostic-plan.json').write_text(json.dumps(r,indent=2));print(json.dumps({'seconds':time.time()-start,'proposals':[{'measure':p['measure'],'pending_rest_proof':p['rest_diagnostic_only_unproved'],'clock_changes':p['changed_clock_or_value_ordinals'],'pitch_changes':p['changed_pitch_ordinals'],'notes':len(p['source_rows'])}for p in r['proposals']],'review':r['review']},indent=2))
