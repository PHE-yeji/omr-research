import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round40';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_backbone_values import stem,read
from source_flag_values import read as oldflag
from source_flag_anchored import read as flag
from source_clock import head_ink
from sloped_stacks import read as stack
from octave_lines import staff_lines
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round39/entrypoint-final';g=cv2.imread(str(run/'baseline/page-03/source.png'),0);seg=load(run/'page-03/augmented-segmentation.json');u=load(run/'page-03/beam-graph.json')['unit'];rows=load(OUT/'next-source-inventory.json');r=next(r for group in rows if group['label']==43 for r in group['rows']if r['ordinal']==229);a=r['assignment'];h=a['head'];staff=seg['staffs'][a['staff_index']];result={'head':h,'unit':u,'head_ink':head_ink(g,{'head':h},u),'staff_lines':staff_lines(staff,h['center'][0]),'readings':[]}
for up in [True,False]:
    s=stem(g,h,u,up);result['readings'].append({'up':up,'stem':s,'old_flag':oldflag(g,h,staff,u,up),'anchored_flag':flag(g,h,staff,u,up),'bare_quarter':read(g,h,staff,u,up,'quarter',0),'stack':None if s is None else stack(g,s['x'],s['free_y'],0,u)})
(OUT/'next-source43-low-quarter.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
