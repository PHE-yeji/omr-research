import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';sys.path[:0]=[str(OUT),str(ROOT/'rhythm')]
from source_paired_clock import plan
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round41/entrypoint-final';case=run/'baseline/page-03';folder=run/'page-03';lines=[];last={}
def capture(frame,event,arg):
    if event=='line'and frame.f_code.co_name=='plan'and frame.f_locals.get('mi')==9:
        lines.append(frame.f_lineno)
        last.update({k:frame.f_locals.get(k)for k in ['i','actual','vv','geo','n','a','valid','sis','paired','clef_events']})
    return capture
sys.settrace(capture)
try:r=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',load(folder/'augmented-segmentation.json'),load(folder/'beam-graph.json')['unit'])
finally:sys.settrace(None)
(OUT/'gate-probe.json').write_text(json.dumps({'last_lines':lines[-70:],'locals':last},indent=2,default=str));print(json.dumps({'last_lines':lines[-40:],'ordinal':last.get('i'),'valid':last.get('valid'),'actual':last.get('actual')},indent=2,default=str))
