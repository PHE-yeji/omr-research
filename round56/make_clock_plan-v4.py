import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round56'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_body_clock import plan
m=json.loads((ROOT/'round55/actual-complete-schumann-v2/manifest.json').read_text());results=[]
for row in m['pages']:
    case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;start=time.time();p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',Path(row['candidate_before_document_context']));(ROOT/f'round56/page{row["page"]}-clock-plan-v4.json').write_text(json.dumps(p,indent=2));summary={'page':row['page'],'seconds':time.time()-start,'proposals':[{'measure':q['measure'],'missing':q['missing_ids'],'changed':[(r['id'],r['source_note'],{k:r[k]for k in ['staff','voice','onset','duration','new_pitch']})for r in q['source_rows']if r['source_note']is not None and(any(r[k]!=r['source_note'][k]for k in ['staff','voice','onset','duration'])or r['new_pitch']!=[r['source_note'][k]for k in ['step','alter','octave']])]}for q in p['proposals']],'review':p['review']};results.append(summary);print(json.dumps(summary,indent=2),flush=True)
(ROOT/'round56/clock-plan-summary-v4.json').write_text(json.dumps(results,indent=2))



