"""Next unresolved source inventory; no candidate modification."""
import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round39';sys.path[:0]=[str(ROOT/'rhythm')]
from source_shared_clock import physical_roles,physical_bars
from source_contested_support import roles
from ledger_pitch import read as ledger
from octave_lines import staff_lines
data=json.loads((ROOT/'round36/unrepaired-source-inventory.json').read_text());old=[r for r in data if r['label']==19];run=ROOT/'round38/entrypoint-final';case=run/'baseline/page-02';folder=run/'page-02';g=cv2.imread(str(case/'source.png'),0);seg=json.loads((folder/'augmented-segmentation.json').read_text());u=json.loads((folder/'beam-graph.json').read_text())['unit'];rows=[]
for r in old:
    a=r['head_assignment'];vv=roles(g,a['head'],seg['staffs'][a['staff_index']],u)if a else[]
    rows.append({'ordinal':r['ordinal'],'token':r['token'],'model':r['model'],'assignment':a,'roles':vv})
    print(json.dumps({'ordinal':r['ordinal'],'token':r['token']['token_index'],'model':[r['model'][k]for k in ['staff','step','alter','octave','onset','duration']],'head':a['head_id']if a else None,'xy':a['head']['center']if a else r['token'].get('image_coordinates'),'source':[(v['type'],v['up'])for v in vv]}))
coords=[r['assignment']['head']['center']for r in rows if r['assignment']];x0,y0=np.min(coords,axis=0);x1,y1=np.max(coords,axis=0);box=[round(x0-3*u),round(y0-5*u),round(x1+3*u),round(y1+4*u)];xa,ya,xb,yb=box;cv2.imwrite(str(OUT/'next-source19.png'),g[ya:yb,xa:xb]);(OUT/'next-source19-diagnosis.json').write_text(json.dumps({'source_only_inventory':rows,'image_crop_box':box,'candidate_not_modified':True},indent=2))
actual=[];pair=sorted({r['assignment']['staff_index']for r in rows if r['assignment']})
for hid,h in enumerate(seg['heads']):
    x,y=h['center']
    if not x0-2*u<x<x1+3*u or not y0-3*u<y<y1+3*u:continue
    si=min(pair,key=lambda i:abs(np.mean(staff_lines(seg['staffs'][i],x))-y));clef=next(r['model']['clef']for r in rows if r['assignment']and r['assignment']['staff_index']==si);geo=ledger(h,seg['staffs'][si],clef,g);vv=roles(g,h,seg['staffs'][si],u)
    actual.append({'head_id':hid,'head':h,'staff_index':si,'geometry':geo,'roles':vv,'owners':[r['ordinal']for r in rows if r['assignment']and r['assignment']['head_id']==hid]})
print('actual-unowned',json.dumps([{'head_id':r['head_id'],'xy':r['head']['center'],'geometry':r['geometry'],'types':[v['type']for v in r['roles']]}for r in actual if not r['owners']]))
(OUT/'next-source19-physical-heads.json').write_text(json.dumps({'pair':pair,'staff_lines':{i:staff_lines(seg['staffs'][i],x0)for i in pair},'actual_heads':actual,'candidate_not_modified':True},indent=2,default=lambda x:x.tolist()if hasattr(x,'tolist')else str(x)))
