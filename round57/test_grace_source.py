import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round57'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_preserved_grace import read
from source_staff_grid_prefix import extend
b=json.loads((ROOT/'round56/page1-clock-plan-v5.json').read_text());g=cv2.imread(b['inference_inputs']['image'],0);seg,_=extend(g,json.loads(Path(b['inference_inputs']['segmentation']).read_text()));u=b['proposals'][0]['unit'];r=next(r for r in json.loads((ROOT/'round57/bar18-diagnosis.json').read_text())['source']['rows']if r['id']=='h41');h,staff=r['head'],seg['staffs'][r['staff_index']];out=ROOT/'round57/grace-controls';out.mkdir(exist_ok=False);records=[]
def check(name,im,expected):
    p=read(im,h,staff,u);passed=bool(p)==expected;records.append({'name':name,'passed':passed});(out/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True)
    if not passed:cv2.imwrite(str(out/(name+'.png')),im);(out/(name+'.json')).write_text(json.dumps(p,indent=2))
    assert passed,name
proof=read(g,h,staff,u);assert proof;check('actual_reduced_head_and_flag',g,True);x,y=h['center'];ss=proof['source_flag']['proof']['source_stem'];fx,fy=ss['x'],ss['free_y']
for name,box in [('erase_body',[x-.7*u,y-.6*u,1.4*u,1.2*u]),('break_stem',[fx-.2*u,fy+.8*u,.4*u,.5*u]),('erase_actual_flag',[fx+.17*u,fy-.3*u,1.2*u,1.6*u])]:
    im=g.copy();xx,yy,w,hh=map(round,box);im[yy:yy+hh,xx:xx+w]=255;check(name,im,False)
(out/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
