import copy,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round26'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_rest_values import read as rests
from source_backbone_values import read as value,stem
from source_flag_values import read as flag
from source_continuous_stacks import read as rails
from sloped_stacks import read as stack
from beam_graph import physical_line
from octave_lines import staff_lines
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());gray=cv2.imread(str(C/'source.png'),0);u=b['unit'];data=json.loads((ROOT/'round26/source-group-evidence.json').read_text());result=[]
for row in data['rows']:
    hh=[]
    for h in row['heads']:
        st=s['staffs'][h['staff_index']];vals=[]
        for up in [True,False]:
            for kind in ['quarter','eighth','16th','32nd','64th']:
                for dots in [0,1]:
                    proof=value(gray,h['head'],st,u,up,kind,dots)
                    if proof:vals.append({'direction':'up'if up else'down','type':kind,'dots':dots,'proof':proof})
        hh.append({'head_id':h['head_id'],'values':vals})
    pb=json.loads((ROOT/f"round26/measure{row['measure']}-probe.json").read_text())['box'];x1,y1,x2,y2=pb;rr=rests(gray,pb,u)
    result.append({'measure':row['measure'],'values':hh,'rest_candidates':rr})
(ROOT/'round26/source-value-evidence.json').write_text(json.dumps(result,indent=2));print(json.dumps([{'measure':r['measure'],'values':[(h['head_id'],[(v['direction'],v['type'],v['dots'])for v in h['values']])for h in r['values']],'rests':[(v['box'],v['kind'],v['accepted'],round(v['margin'],3))for v in r['rest_candidates']]}for r in result],indent=2))
