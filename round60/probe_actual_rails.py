import json,sys,itertools
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_continuous_stacks import read as continuous
from source_stem_role_values import short_continuous
OUT=ROOT/'round60';p=json.loads((OUT/'page1-inventory-v1.json').read_text());c=next(c for c in p['candidates']if c['staff_indices']==[2,3]and c['barlines'][0]['x']==1439);m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());case=Path(m['pages'][0]['case']);g=cv2.imread(str(case/'source.png'),0);u=19.205557600294412;rr=[r for r in c['rows']if r['staff']=='2'and r['value']['type']=='eighth'];out=[]
for a,b in itertools.combinations(rr,2):
    sa,sb=a['value']['stem'],b['value']['stem'];x1,x2=sorted([sa['x'],sb['x']]);aa=[r for r in rr if x1<=r['value']['stem']['x']<=x2];aa.sort(key=lambda r:r['value']['stem']['x'])
    if x2-x1<1.5*u:continue
    slope=(aa[-1]['value']['stem']['free_y']-aa[0]['value']['stem']['free_y'])/(x2-x1);intercept=aa[0]['value']['stem']['free_y']-slope*x1
    if abs(slope)>.5:continue
    beam={'slope':slope,'intercept':intercept,'attacks':[{'stem_x':r['value']['stem']['x'],'heads':[{'head_id':r['id'],'head_center':r['head']['center'],'stem_x':r['value']['stem']['x'],'stem_direction':r['value']['stem']['direction']}]}for r in aa]};proof=continuous(g,beam,u)if x2-x1>=2*u else short_continuous(g,beam,u);out.append({'ids':[r['id']for r in aa],'stem_ends':[(r['value']['stem']['x'],r['value']['stem']['free_y'])for r in aa],'beam':beam,'proof':proof})
(OUT/'actual-rail-diagnosis-v1.json').write_text(json.dumps(out,indent=2));print(json.dumps([{'ids':r['ids'],'proof':r['proof']is not None,'ends':r['stem_ends']}for r in out],indent=2))
