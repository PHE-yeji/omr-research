import json
import linecache
import sys
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round65';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_symbol_owned_chord_clock_v2 import plan
load=lambda p:json.loads(Path(p).read_text());row=load(R/'round64/actual-complete-satie/manifest.json')['pages'][1];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;events=[];last={}
def trace(frame,event,arg):
 if frame.f_code==plan.__code__:
  d=frame.f_locals
  if event=='line':events.append({'line':frame.f_lineno,'code':linecache.getline(frame.f_code.co_filename,frame.f_lineno).strip(),'measure':d.get('mi')})
  if event=='return':
   for key in ['valid','mi','residual','removed','missing','keys','clock','vertical','byhead','binding','model','rows','source','explicit','key','absent','r']:
    value=d.get(key)
    try:json.dumps(value);last[key]=value
    except(TypeError,ValueError):last[key]=str(value)
 return trace
sys.settrace(trace)
try:p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',row['candidate_before_document_context'])
finally:sys.settrace(None)
(O/'plan-trace-v2.json').write_text(json.dumps({'plan':p,'last':last,'execution':events},indent=2));print(json.dumps({'last_lines':events[-18:],'valid':last.get('valid'),'mi':last.get('mi'),'residual':last.get('residual'),'byhead':last.get('byhead')},indent=2))

