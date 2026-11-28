import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round41';sys.path[:0]=[str(OUT),str(ROOT/'rhythm')]
from source_quantized_clock import plan
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round40/entrypoint-final';case=run/'baseline/page-03';folder=run/'page-03';trace=[]
def capture(frame,event,arg):
    if event=='line'and frame.f_code.co_name=='plan'and frame.f_locals.get('mi')==10:
        trace.append(frame.f_lineno)
        if frame.f_locals.get('ti')is not None and frame.f_locals.get('point')and 'candidates'in frame.f_locals:
            row={k:frame.f_locals.get(k)for k in ['ti','t','point','candidates','proof','ys','lb','rb']}
            (OUT/'rest-probe.json').write_text(json.dumps(row,indent=2,default=lambda o:o.tolist()if hasattr(o,'tolist')else str(o)))
    return capture
sys.settrace(capture)
try:r=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',load(folder/'augmented-segmentation.json'),load(folder/'beam-graph.json')['unit'])
finally:sys.settrace(None)
print('trace-tail',trace[-20:]);print((OUT/'rest-probe.json').read_text())
