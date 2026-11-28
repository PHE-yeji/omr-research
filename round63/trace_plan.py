import json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round63'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_recovered_chord_clock import plan
O=R/'round63';old=json.loads((O/'page1-plan-v1.json').read_text());path=plan.__code__.co_filename;traces={}
def trace(frame,event,arg):
 if event=='call':return trace if frame.f_code.co_filename==path else None
 if event=='line'and frame.f_code.co_filename==path:
  v=frame.f_locals;mi=v.get('mi')
  if mi is not None:
   row=traces.setdefault(str(mi),{'lines':[]});row['lines'].append(frame.f_lineno)
   for k in ['valid','binding','byhead','measures','sig','missing','clock','vertical','keys']:
    if k in v and k!='sig':
     value=v[k]
     if k=='byhead':value=dict(value)
     if k=='measures':value=list(value)
     if k=='missing':value=[q['id']for q in value]
     if k=='clock':value={j:value[j]for j in ['accepted','distinct_clock_projections']}
     if k=='keys':value=[q.get('accepted')for q in value]
     row[k]=value
   if 'current'in v and 'baseline'in v and 'sig'in v:row['current_signatures']=[v['sig'](n)for i,n in v['current']];row['baseline_signatures']=[v['sig'](n)for i,n in v['baseline']]
 return trace
sys.settrace(trace)
try:p=plan(**{k:Path(v)for k,v in old['inference_inputs'].items()},candidate=old['candidate'])
finally:sys.settrace(None)
(O/'plan-trace-v1.json').write_text(json.dumps(traces,indent=2));print(json.dumps({k:{j:v for j,v in q.items()if j not in ['current_signatures','baseline_signatures','lines','vertical']}|{'last_lines':q['lines'][-15:]}for k,q in traces.items()},indent=2))
