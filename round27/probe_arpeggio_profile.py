import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round27'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_arpeggio_probe_reader import read
s=json.loads((ROOT/'round20/first-inference/page-04/augmented-segmentation.json').read_text());u=json.loads((ROOT/'round20/first-inference/page-04/beam-graph.json').read_text())['unit'];g=cv2.imread(str(ROOT/'round20/first-inference/baseline/page-04/source.png'),0);heads=[s['heads'][i]for i in [33,34,40]];proof=read(g,heads,s['staffs'][5],u);rows=[]
def test(name,im,expected):
    p=read(im,heads,s['staffs'][5],u);rows.append({'name':name,'expected':expected,'actual':p is not None,'pass':(p is not None)==expected})
test('actual-wavy-line',g,True)
im=g.copy();x1,y1,x2,y2=json.loads((ROOT/'round27/arpeggio-probe.json').read_text())['source_region'];cv2.rectangle(im,(x1,y1),(x2,y2),255,-1);test('erase-whole-wavy-line',im,False)
cv2.line(im,(round((x1+x2)/2),y1),(round((x1+x2)/2),y2),0,3);test('replace-with-straight-line',im,False)
im=g.copy();cv2.rectangle(im,(x1,round((y1+y2)/2-.5*u)),(x2,round((y1+y2)/2+.5*u)),255,-1);test('erase-middle-wave-span',im,False)
result={'diagnostic_only_no_candidate_changed':True,'proof':proof,'controls':rows,'all_passed':all(r['pass']for r in rows)};(ROOT/'round27/arpeggio-profile-probe.json').write_text(json.dumps(result,indent=2));print(json.dumps({'proof':None if proof is None else{k:v for k,v in proof.items()if k!='source_profile_x'},'controls':rows,'all_passed':result['all_passed']},indent=2))
