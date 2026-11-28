"""Inventory real primitive failure stages, independent of references."""
import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from octave_lines import staff_lines
from source_backbone_values import stem
from source_clock import head_ink
from sloped_stacks import read as stack
p=json.loads((ROOT/'round55/whole-inventory-v1.json').read_text())[0];g=cv2.imread(str(Path(p['case'])/'source.png'),0);seg=json.loads((ROOT/'round55/page1-extended-segmentation.json').read_text());u=p['unit'];out=[]
for wide in p['wide']:
    if not wide['pair']:continue
    for body in wide['pair']['bodies']:
        h=body['head'];x,y=h['center'];si=min(range(len(seg['staffs'])),key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));staff=seg['staffs'][si];predicted=staff_lines(staff,x);lx,rx=round(x-5*u),round(x+5*u);projections=[];actual=[]
        for sy in predicted:
            ya,yb=round(sy-.4*u),round(sy+.4*u)+1;a=np.sum(g[ya:yb,lx:rx]<140,axis=1);hits=np.flatnonzero(a>=.85*a.max());projections.append({'predicted':sy,'rows':[(ya+i,int(v))for i,v in enumerate(a)],'max_support':int(a.max()),'hits':[int(ya+i)for i in hits],'spread':int(hits[-1]-hits[0]),'required_min_support':6*u,'required_max_spread':.3*u});actual.append(ya+float(hits.mean()))
        fit=np.polyfit(np.arange(5),actual,1);r={'blob_id':wide['head_id'],'kind':body['kind'],'head':h,'staff_index':si,'projections':projections,'fit_step':float(fit[0]),'fit_error':float(max(abs(v-np.polyval(fit,i))for i,v in enumerate(actual))),'unit':u}
        if body['kind']=='filled':
            ss=body['actual_stems'][0];up=ss['direction']=='up';side=1 if up else-1;xa,xb=sorted([round(ss['x']+side*.2*u),round(ss['x']+side*.95*u)]);ya,yb=sorted([round(ss['free_y']+(-.25 if up else .25)*u),round(ss['free_y']+(2.3 if up else-2.3)*u)]);patch=(g[ya:yb,xa:xb]<140).astype('uint8');r.update(head_ink=head_ink(g,{'head':h},u),stem=ss,stack=stack(g,ss['x'],ss['free_y'],0,u),flag_corridor=[xa,ya,xb-xa,yb-ya],corridor_max_distance=float(cv2.distanceTransform(patch,cv2.DIST_L2,3).max()),corridor_gate=.12*u);cv2.imwrite(str(ROOT/f'round56/blob{wide["head_id"]}-filled-corridor.png'),patch*255)
        cv2.imwrite(str(ROOT/f'round56/blob{wide["head_id"]}-{body["kind"]}-source.png'),g[round(y-6*u):round(y+4*u),round(x-6*u):round(x+6*u)]);out.append(r)
(ROOT/'round56/primitive-diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps([{'blob':r['blob_id'],'kind':r['kind'],'ruler_bad_rows':[(j,v['spread'],v['max_support'])for j,v in enumerate(r['projections'])if v['spread']>.3*u or v['max_support']<6*u],'fit_step':r['fit_step'],'fit_error':r['fit_error'],'head_ink':r.get('head_ink'),'stack':r.get('stack'),'corridor_max':r.get('corridor_max_distance'),'corridor_gate':r.get('corridor_gate')}for r in out],indent=2))
