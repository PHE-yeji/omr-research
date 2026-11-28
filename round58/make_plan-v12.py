import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_multirole_clock import plan
m=json.loads((ROOT/'round57/actual-complete-schumann/manifest.json').read_text());summaries=[]
for row in m['pages']:
    case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;t=time.time()
    p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',Path(row['candidate_before_document_context']))
    (ROOT/f'round58/page{row["page"]}-role-plan-v12.json').write_text(json.dumps(p,indent=2))
    s={'page':row['page'],'seconds':round(time.time()-t,2),'proposals':[{'measure':q['measure'],'missing':q['missing_ids'],'streams':[(st['voice'],st['end'],st['empty_tail'])for st in q['source_streams']]}for q in p['proposals']],'review':p['review']};summaries.append(s);print(json.dumps(s,indent=2),flush=True)
(ROOT/'round58/role-plan-summary-v12.json').write_text(json.dumps(summaries,indent=2))
