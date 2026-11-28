import copy,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round56'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_competing_staff_shapes import measured_lines
from source_shared_half_stem import read as shared
from source_body_inventory_v2 import read as inventory
OUT=ROOT/'round56/geometry-controls';OUT.mkdir(exist_ok=False);records=[]
def record(name,passed):records.append({'name':name,'passed':bool(passed)});(OUT/'progress.json').write_text(json.dumps(records,indent=2));assert passed,name
raw=json.loads((ROOT/'round55/whole-inventory-v1.json').read_text())[0];g=cv2.imread(str(Path(raw['case'])/'source.png'),0);seg=json.loads((ROOT/'round55/page1-extended-segmentation.json').read_text());u=raw['unit']
for hid,si in [(159,3),(1,7)]:
    head=next(q for q in raw['wide']if q['head_id']==hid)['pair']['bodies'][0]['head'];ruler=measured_lines(g,head,seg['staffs'][si],u);record('actual_competing_stroke_grid_'+str(hid),ruler is not None)
    x=head['center'][0]
    for j,p in enumerate(ruler['proofs'][:5]):
        im=g.copy();y=p['y'];im[round(y-.18*u):round(y+.18*u)+1,round(x-5*u):round(x+5*u)+1]=255;rr=measured_lines(im,head,seg['staffs'][si],u);record(f'erase_true_staff{hid}_line{j}',rr is None)
u=20.;im=np.full((500,600),255,np.uint8);staff={'points':[{'source_lines':[[x,y]for y in [100,120,140,160,180]]}for x in [50,550]]};head={'center':[300,210],'size':[24,19]}
for y in [100,120,140,160,180]:cv2.line(im,(50,y),(550,y),0,2)
record('synthetic_single_grid',measured_lines(im,head,staff,u)is not None)
for y in [106,126,146,166,186]:cv2.line(im,(50,y),(550,y),0,2)
record('two_complete_competing_grids_refused',measured_lines(im,head,staff,u)is None)
data=json.loads((ROOT/'round56/page1-competing-inventory.json').read_text());c=next(c for c in data['candidates']if c['barlines'][0]['x']>1900);r=next(r for r in c['rows']if r['id']=='h189');peer=next(r for r in c['rows']if r['id']=='h192');physical=[{'id':p['id'],'head':p['head'],'staff_index':p['staff_index']}for p in c['rows']];u=raw['unit'];row={**r,'physical_staff':seg['staffs'][r['staff_index']]};rr=shared(g,row,physical,u);record('actual_short_hollow_member_shared_stem',len(rr)==1)
stem=rr[0];im=g.copy();y=(peer['head']['center'][1]+r['head']['center'][1])/2;im[round(y-.2*u):round(y+.2*u)+1,round(stem['x']-.18*u):round(stem['x']+.18*u)+1]=255;record('broken_actual_connecting_stem_refused',not shared(im,row,physical,u));record('missing_positive_peer_refused',not shared(g,row,[p for p in physical if p['id']!=peer['id']],u))
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))
