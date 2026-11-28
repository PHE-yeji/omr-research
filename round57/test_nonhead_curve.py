import argparse,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round57'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_nonhead_curve import read
from source_adjacent_whole import templates
from source_staff_grid_prefix import extend
from octave_lines import staff_lines
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);ap.add_argument('--version',default='v2');a=ap.parse_args();OUT=ROOT/f'round57/nonhead-controls-{a.shard}-{a.version}';OUT.mkdir(exist_ok=False)
b=json.loads((ROOT/'round56/page1-clock-plan-v5.json').read_text());g=cv2.imread(b['inference_inputs']['image'],0);seg,_=extend(g,json.loads(Path(b['inference_inputs']['segmentation']).read_text()));h=seg['heads'][66];u=b['proposals'][0]['unit'];hx,hy=h['center'];si=min(range(len(seg['staffs'])),key=lambda i:abs(np.mean(staff_lines(seg['staffs'][i],hx))-hy));staff=seg['staffs'][si];records=[]
def check(name,im,expected):
    r=read(im,h,staff,u);passed=r['accepted']==expected;row={'name':name,'passed':passed,'accepted':r['accepted'],'reason':r['reason']};records.append(row);(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True)
    if not passed:cv2.imwrite(str(OUT/(name+'.png')),im);(OUT/(name+'.json')).write_text(json.dumps(r,indent=2))
    assert passed,name
check('actual_full_curve',g,True)
if a.shard==0:
    actual=read(g,h,staff,u);curve=actual['actual_curve'];x,y,w,hh=curve['source_box']
    for name,box in [('erase_curve',[x-1,y-1,w+2,hh+2]),('break_midpoint',[hx-.15*u,hy-u,.3*u,2*u]),('remove_left_end',[x-1,y-1,.4*u,hh+2]),('remove_right_end',[x+w-.4*u,y-1,.4*u+1,hh+2])]:
        im=g.copy();xx,yy,ww,height=map(round,box);im[yy:yy+height,xx:xx+ww]=255;check(name,im,False)
    for j,sy in enumerate(actual['actual_ruler']['lines'][:5]):
        im=g.copy();im[round(sy-.2*u):round(sy+.2*u)+1,round(hx-5.1*u):round(hx+5.1*u)]=255;check(f'erase_ruler_{j}',im,False)
for i,t in enumerate(templates(round(u,1))):
    if i%2!=a.shard:continue
    for dx,dy in [(0,0),(.5,.5),(-.5,-.5)]:
        im=g.copy();glyph=t['ink'];hh,w=glyph.shape;x=round(hx+dx*u)-w//2;y=round(hy+dy*u)-hh//2;crop=im[y:y+hh,x:x+w];crop[glyph>0]=0
        check(f'{t["font"]}_{t["scale"]}_{t["kind"]}_{dx}_{dy}',im,False)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2))
