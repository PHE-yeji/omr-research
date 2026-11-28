import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round27'))
from grace_slash import read
p=json.loads((ROOT/'round27/clock-v1/plan.json').read_text())['proposals'][0]['graces'][0];g=cv2.imread(str(ROOT/'round20/first-inference/baseline/page-04/source.png'),0);u=json.loads((ROOT/'round20/first-inference/page-04/beam-graph.json').read_text())['unit'];q=read(g,p['small_head'],p['actual_stem'],u);cv2.imwrite(str(ROOT/'round27/grace-slash-source.png'),cv2.resize(g[480:560,405:462],None,fx=5,fy=5,interpolation=cv2.INTER_NEAREST));(ROOT/'round27/grace-slash-probe.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
