import json,sys,cv2,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round48/prefix-controls';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round48')]
from source_staff_prefix import read
seg=json.loads((ROOT/'round47/first-inference/baseline/page-01/segmentation.json').read_text());g=cv2.imread(str(ROOT/'round47/first-inference/baseline/page-01/source.png'),0);s=seg['staffs'][3];start=s['points'][0]['source_lines'][0][0];target=seg['staffs'][2]['points'][0]['source_lines'][0][0];ys=[p[1]for p in s['points'][0]['source_lines']];u=float(np.median(np.diff(ys)));base=read(g,start,target,ys,u);records=[]
def record(name,proof,expected):
    passed=bool(proof and proof['accepted'])==expected;records.append({'name':name,'passed':passed,'proof':proof});(OUT/'progress.json').write_text(json.dumps(records,indent=2));assert passed,name
record('actual_five_long_lines',base,True)
assert base
for line in range(5):
    image=g.copy();y=base['actual_lines'][line];image[round(y-.25*u):round(y+.25*u)+1,round(target):round(start)]=255;record(f'erase_actual_line{line}',read(image,start,target,ys,u),False)
for line in range(5):
    image=g.copy();y=base['actual_lines'][line];x=round((target+start)/2);image[round(y-.25*u):round(y+.25*u)+1,x-round(u):x+round(u)]=255;record(f'break_actual_line{line}',read(image,start,target,ys,u),False)
image=g.copy();image[:,round(target):round(start)]=255;record('no_source_prefix',read(image,start,target,ys,u),False)
record('wrong_vertical_lattice',read(g,start,target,[y+u/2 for y in ys],u),False)
record('no_truncated_interval',read(g,start,start-u,ys,u),False)
(OUT/'results.json').write_text(json.dumps({'passed':len(records),'total':len(records),'all_passed':True,'records':records},indent=2));print(json.dumps({'passed':len(records),'all_passed':True}))
