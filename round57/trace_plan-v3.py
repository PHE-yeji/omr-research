import inspect,json,linecache,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round57'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_body_clock import plan
m=json.loads((ROOT/'round56/actual-complete-schumann/manifest.json').read_text());row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;events=[]
def trace(frame,event,arg):
    if frame.f_code.co_name=='plan'and Path(frame.f_code.co_filename).resolve()==Path(inspect.getfile(plan)).resolve()and event=='line':
        local=frame.f_locals;c=local.get('c',{})
        if c.get('source_nonhead_exclusions'):
            fields={k:local.get(k)for k in ['mi','valid','residual']};fields.update({k:len(local[k])for k in ['models','now','rows','owned','remaining','missing','keys']if k in local});fields['issues']=c['issues'];events.append({'line':frame.f_lineno,'code':linecache.getline(frame.f_code.co_filename,frame.f_lineno).strip(),**fields})
    return trace
sys.settrace(trace)
p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',Path(row['candidate_before_body_clock']))
sys.settrace(None);(ROOT/'round57/clock-trace-v3.json').write_text(json.dumps(events,indent=2));print(json.dumps(events[-20:],indent=2))
