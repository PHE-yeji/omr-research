"""Read-only exact execution trace for the still-unmodified physicalbar5."""
import inspect,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_recovered_chord_clock import plan
O=R/'round63';p=json.loads((O/'page1-plan-v6.json').read_text());source=Path(inspect.getsourcefile(plan)).read_text().splitlines();lines=[];last={}
def trace(frame,event,arg):
 if event=='call':return trace if frame.f_code==plan.__code__ else None
 if frame.f_code==plan.__code__ and event=='line':
  d=frame.f_locals;c=d.get('c',{})
  if c.get('staff_indices')==[0,1]and c.get('barlines',[{}])[0].get('x')==1405:
   lines.append({'line':frame.f_lineno,'source':source[frame.f_lineno-1]})
   for k in ['valid','mi','removed','missing','vertical','keys','assignments','streams','byhead']:
    if k in d:
     q=d[k]
     if k=='missing':q=[r['id']for r in q]
     if k=='keys':q=[r.get('accepted')for r in q]
     if k=='byhead':q=dict(q)
     last[k]=q
 return trace
sys.settrace(trace)
try:z=plan(**{k:Path(v)for k,v in p['inference_inputs'].items()},candidate=p['candidate'])
finally:sys.settrace(None)
(O/'exact-remaining-bar-trace.json').write_text(json.dumps({'lines':lines,'last':last},indent=2));print(json.dumps({'last_lines':lines[-18:],'valid':last.get('valid'),'mi':last.get('mi'),'removed':last.get('removed'),'missing':last.get('missing')},indent=2))
