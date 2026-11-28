import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round55'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_missing_body import plan
m=json.loads((ROOT/'round54/cached-complete-schumann/manifest.json').read_text());results=[]
for row in m['pages']:
    case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;start=time.time();result=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',Path(row['candidate_before_document_context']));(ROOT/f'round55/page{row["page"]}-missing-plan-v6.json').write_text(json.dumps(result,indent=2));summary={'page':row['page'],'seconds':time.time()-start,'proposals':[{'measure':p['measure'],'missing':[(r['id'],r['step'],r['alter'],r['octave'],r['onset'],r['duration'],r['voice'])for r in p['source_rows']if r['id']in p['missing_ids']]}for p in result['proposals']],'review':result['review']};results.append(summary);print(json.dumps(summary,indent=2),flush=True)
(ROOT/'round55/missing-plan-summary-v6.json').write_text(json.dumps(results,indent=2))





