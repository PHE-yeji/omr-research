import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round57'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_body_clock import plan
m=json.loads((ROOT/'round56/actual-complete-schumann/manifest.json').read_text());summaries=[]
for row in m['pages']:
    case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;t=time.time()
    p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',Path(row['candidate_before_body_clock']))
    (ROOT/f'round57/page{row["page"]}-body-plan-v4.json').write_text(json.dumps(p,indent=2))
    s={'page':row['page'],'seconds':round(time.time()-t,2),'proposals':[{'measure':q['measure'],'missing':q['missing_ids'],'nonheads':[(n['id'],n['proof']['reason'])for n in q['source_nonhead_exclusions']],'changed':[(r['id'],r['source_note'],{k:r[k]for k in ['staff','voice','onset','duration','new_pitch']})for r in q['source_rows']if r['source_note']and(any(r[k]!=r['source_note'][k]for k in ['staff','voice','onset','duration'])or r['new_pitch']!=[r['source_note'][k]for k in ['step','alter','octave']])]}for q in p['proposals']],'review':p['review']};summaries.append(s);print(json.dumps(s,indent=2),flush=True)
(ROOT/'round57/body-plan-summary-v4.json').write_text(json.dumps(summaries,indent=2))
