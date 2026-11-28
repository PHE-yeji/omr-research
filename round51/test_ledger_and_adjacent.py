import json,sys,cv2,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round51/shape-controls';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round51'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_ledger_head_shapes import read as ledger
from source_adjacent_whole import read as adjacent
load=lambda p:json.loads(Path(p).read_text());p=load(ROOT/'round50/measure2-inventory.json');g=cv2.imread(p['source'],0);seg=load(p['segmentation']);u=p['unit'];records=[]
for hid,kind in[(259,'half'),(264,'half'),(270,'filled'),(271,'half'),(242,'half'),(254,'half')]:
    r=next(r for r in p['physical_head_inventory']if r['head_id']==hid);proof=ledger(g,r['head'],seg['staffs'][r['staff_index']],u);good=[q for q in proof if q['accepted']];passed=len(good)==1 and good[0]['kind']==kind;records.append({'name':f'actual_head{hid}_{kind}','passed':passed,'proof':proof});assert passed
wide=next(r for r in p['physical_head_inventory']if r['head_id']==230)['head'];proof=adjacent(g,wide,u);assert proof;records.append({'name':'actual_adjacent_whole_and_quarter_heads','passed':True,'proof':proof})
for body in proof['bodies']:
    image=g.copy();x,y=body['center'];w,h=body['size'];image[round(y-h*.65):round(y+h*.65),round(x-w*.55):round(x+w*.55)]=255;rr=adjacent(image,wide,u);passed=rr is None;records.append({'name':'erase_actual_'+body['kind'],'passed':passed,'proof':rr});assert passed
for body in proof['bodies']:
    image=g.copy();x,y=body['center'];cv2.ellipse(image,(round(x),round(y)),(round(.4*u),round(.24*u)),-20,0,360,0,-1);rr=adjacent(image,wide,u);passed=rr is None if body['kind']=='whole'else rr is not None;records.append({'name':'fill_actual_'+body['kind']+'_core','passed':passed,'proof':rr});assert passed
for hid in[259,264]:
    r=next(r for r in p['physical_head_inventory']if r['head_id']==hid);image=g.copy();x,y=r['head']['center'];cv2.ellipse(image,(round(x),round(y)),(round(.4*u),round(.24*u)),-20,0,360,0,-1);rr=ledger(image,r['head'],seg['staffs'][r['staff_index']],u);passed=not any(q['accepted']and q['kind']=='half'for q in rr);records.append({'name':f'fill_hollow_head{hid}_no_false_half','passed':passed,'proof':rr});assert passed
(OUT/'results.json').write_text(json.dumps({'passed':len(records),'total':len(records),'all_passed':True,'records':records},indent=2));print(json.dumps({'passed':len(records),'all_passed':True}))
