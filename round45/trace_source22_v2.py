import json,sys,time,linecache
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round45';sys.path[:0]=[str(OUT),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_rest_clock import plan
load=lambda p:json.loads(Path(p).read_text());d=load(OUT/'source22-correct-diagnosis.json');events=[];target=str((OUT/'source_rest_clock.py').resolve())
def trace(frame,event,arg):
 if event=='line'and frame.f_code.co_filename==target and frame.f_code.co_name=='plan'and frame.f_locals.get('mi')==4:
  v=frame.f_locals;record={'line':frame.f_lineno,'code':linecache.getline(target,frame.f_lineno).strip(),'valid':v.get('valid')}
  for k in ['nn','cc','rows','owned','owners','options','partitions','proofs','hooks','source_keys','pitch_changes','fields_changed']:
   if k in v:record[k+'_len']=len(v[k])
  events.append(record)
 return trace
sys.settrace(trace);p=plan(d['image'],d['primary'],d['tokens'],load(d['segmentation']),d['unit'],d['candidate']);sys.settrace(None);(OUT/'source22-flow-trace-v2.json').write_text(json.dumps(events,indent=2));print(json.dumps(events[-16:],indent=2))
