import json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_consensus_sign_exclusion import read
O=R/'round63';old=json.loads((O/'page1-plan-v4.json').read_text());g=cv2.imread(old['inference_inputs']['image'],0);seg=json.loads(Path(old['inference_inputs']['segmentation']).read_text());c=next(c for c in json.loads((O/'page1-inventory-v1.json').read_text())['candidates']if c['staff_indices']==[2,3]and c['barlines'][0]['x']==205);r=next(r for r in c['rows']if r['staff']=='2'and r['step']=='F');u=19.044166359955852
def trace(frame,event,arg):
 if frame.f_code==read.__code__ and event=='return':print('returned at',frame.f_lineno,'local fit lengths',len(frame.f_locals.get('fits',[])),'stem count',len(frame.f_locals.get('stems',[])),'peerid',frame.f_locals.get('r',{}).get('id'))
 return trace
sys.settrace(trace)
try:q=read(g,r['head'],seg['staffs'][r['staff_index']],u,205,c['rows'])
finally:sys.settrace(None)
(O/'missing-sign-diagnosis-v2.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
