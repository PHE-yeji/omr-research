import copy,json,sys,cv2,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round44/hook-controls';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round44'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_secondary_hook import read
load=lambda p:json.loads(Path(p).read_text());p=load(ROOT/'round44/counterstem-partition.json')['partition'];l=load(ROOT/'round44/source-details.json')['slow_mixed_primary_stack']['actual_rails'][0];g=cv2.imread(str(ROOT/'round43/entrypoint-final/baseline/page-03/source.png'),0);u=19.20551819813619;a,b=[r for r in p['streams'][1]if r['value']['beam_level']>0];proof=read(g,b,a,l,u);assert proof and proof['mark']=='backward hook';checks=[{'name':'actual_secondary_hook_length_contact_and_gap','passed':True}]
variants={};x0,x1=proof['source_x_start'],round(b['value']['stem']['x']);sl,ic=proof['slope'],proof['intercept']
def erase_range(left,right):
 q=g.copy()
 for xx in range(left,right+1):
  yy=sl*xx+ic;q[round(yy-.35*u):round(yy+.35*u)+1,xx]=255
 return q
variants['erase_actual_hook']=erase_range(x0,x1-2)
variants['disconnect_hook_from_stem']=erase_range(x1-4,x1-2)
variants['shorten_hook_below_minimum']=erase_range(x0,x1-round(.45*u))
variants['cut_hook_middle']=erase_range(x0+7,x0+10)
q=g.copy()
for xx in range(round(a['value']['stem']['x'])+2,x0+1):
 yy=sl*xx+ic;q[round(yy-.25*u):round(yy+.25*u)+1,xx]=0
variants['extend_secondary_to_other_stem']=q
for name,q in variants.items():
 r=read(q,b,a,l,u);cv2.imwrite(str(OUT/(name+'.png')),q);checks.append({'name':name,'passed':r is None,'result':r});assert r is None,name
for axis in ['horizontal','vertical','both']:
 q=np.flip(g,axis=1 if axis=='horizontal'else 0)if axis!='both'else np.flip(g,axis=(0,1));aa,bb,ll=copy.deepcopy((a,b,l));height,width=g.shape
 for r in [aa,bb]:
  if axis in ['horizontal','both']:
   r['head']['center'][0]=width-1-r['head']['center'][0];r['value']['stem']['x']=width-1-r['value']['stem']['x']
  if axis in ['vertical','both']:
   r['head']['center'][1]=height-1-r['head']['center'][1];r['value']['up']=not r['value']['up'];r['value']['stem']['direction']='up'if r['value']['up']else'down'
 if axis in ['horizontal','both']:ll['intercept']+=ll['slope']*(width-1);ll['slope']=-ll['slope']
 if axis in ['vertical','both']:ll['intercept']=height-1-ll['intercept'];ll['slope']=-ll['slope']
 r=read(q,bb,aa,ll,u);expected='forward hook'if axis in ['horizontal','both']else'backward hook';passed=r is not None and r['mark']==expected;checks.append({'name':axis+'_source_mirror_direction','passed':passed,'result':r});assert passed,axis
(OUT/'results.json').write_text(json.dumps({'passed':len(checks),'total':len(checks),'all_passed':True,'checks':checks},indent=2));print(json.dumps({'passed':len(checks),'all_passed':True}))
