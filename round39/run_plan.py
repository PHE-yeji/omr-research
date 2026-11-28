import json,sys,time,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round39';sys.path[:0]=[str(OUT),str(ROOT/'rhythm')]
from source_contested_clock import plan
from score_mapping import align
from source_contested_support import resolve_contested,detached_quarter
from repair_octave import written_index
import cv2
run=ROOT/'round38/entrypoint-final';case=run/'baseline/page-01';folder=run/'page-01'
seg=json.loads((folder/'augmented-segmentation.json').read_text());u=json.loads((folder/'beam-graph.json').read_text())['unit'];start=time.time()
r=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,u)
(OUT/'plan.json').write_text(json.dumps(r,indent=2))
print(json.dumps({'seconds':round(time.time()-start,2),'proposals':[{'measure':p['measure'],'removed':p['removed_note_ordinals'],'lengths':p['complete_stream_lengths']}for p in r['proposals']],'review':r['review']},indent=2))
notes,reject=align(ET.parse(case/'source.musicxml').getroot(),json.loads((case/'tokens.json').read_text()))
g=cv2.imread(str(case/'source.png'),0);aa,diagnosis=resolve_contested(notes,seg,[],g,2,{1:0},written_index)
(OUT/'ownership.json').write_text(json.dumps(diagnosis,indent=2))
print('ownership',json.dumps(diagnosis['contests'],default=str))
print('tied-quarter',json.dumps(detached_quarter(g,seg['heads'][74],seg['staffs'][9],u)))
trace=[]
def capture(frame,event,arg):
    if event=='line'and frame.f_code.co_name=='plan'and frame.f_locals.get('mi')==13:
        trace.append(frame.f_lineno)
        if frame.f_lineno==114 and not frame.f_locals.get('roles'):
            print('unread-role',frame.f_locals.get('i'),frame.f_locals.get('a',{}).get('head_id'))
        if frame.f_lineno==155:
            print('streams',json.dumps([[{'ordinal':r.get('ordinal'),'token':r.get('token_index'),'x':r['x'],'type':r['type'],'level':r.get('value',{}).get('beam_level'),'rest':r.get('rest',False)}for r in stream]for stream in frame.f_locals['streams']]))
    return capture
sys.settrace(capture)
try:plan(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,u)
finally:sys.settrace(None)
print('trace-tail',trace[-45:])
for i in [284,286,287]:
    n=notes[i];print(i,ET.tostring(n['node'],encoding='unicode'))
