import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round18'),str(ROOT/'rhythm')]
from sloped_stacks import read,refine
folder=ROOT/'round17/op27-full-entry';gray=cv2.imread(str(folder/'baseline/page-04/source.png'),0);b=json.loads((folder/'page-04/beam-graph.json').read_text());rows=[]
for beam in b['beams']:
    if beam['id'] not in[22,39,41,45,47]:continue
    records=[]
    for a in beam['attacks']:
        x=a['stem_x'];y=beam['slope']*x+beam['intercept'];v=read(gray,x,y,beam['slope'],b['unit']);records.append({'x':x,'before':a['physical_beam_count'],'actual':v})
    refined=refine(gray,beam,b['unit']);rows.append({'beam_id':beam['id'],'slope':beam['slope'],'records':records,'refined':refined});print(beam['id'],beam['slope'],[(v['before'],v['actual']['count'])for v in records],None if refined is None else [(r['slope'],r['intercept'])for r in refined['actual_rails']])
(ROOT/'round18/stack-probes.json').write_text(json.dumps(rows,indent=2))
