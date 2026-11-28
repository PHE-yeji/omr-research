import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round54'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_document_ties import plan
manifest=json.loads((ROOT/'round53/cached-complete-mendelssohn-v2/manifest.json').read_text());pages=[{k:r[k]for k in ['page','case','candidate','xml_boundary_measure_map']}for r in manifest['pages']];start=time.time();p=plan(pages,Path(manifest['candidate']));(ROOT/'round54/document-tie-plan-v4.json').write_text(json.dumps(p,indent=2));print(json.dumps({'seconds':time.time()-start,'proposals':[{'start':q['start']['identity'],'stop':q['stop']['identity'],'ordinals':[q['start_ordinal'],q['stop_ordinal']]}for q in p['proposals']],'review':p['review']},indent=2))



