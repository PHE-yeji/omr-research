import hashlib,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from beam_graph import runs
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();frozen=load(ROOT/'round41/stack-final-frozen.json');assert len(frozen)==160 and all(sha(r['path'])==r['sha256']for r in frozen);(OUT/'prior-verification.json').write_text(json.dumps({'previous_goal_turn':'progress','all160_current_hashes_match':True,'goal_complete':False},indent=2));data=load(ROOT/'round41/next-source42-typed-roles.json');r=next(r for r in data['rows']if r['ordinal']==207);h=r['head'];g=cv2.imread(str(ROOT/'round41/entrypoint-final/baseline/page-03/source.png'),0);u=load(ROOT/'round41/entrypoint-final/page-03/beam-graph.json')['unit'];cx,cy=h['center'];a,b=round(cy-1.0*u),round(cy+4*u);rows=[]
for x in range(round(cx-h['size'][0]/2-.24*u),round(cx-h['size'][0]/2+.24*u)+1):
    ink=np.any(g[a:b,x-1:x+2]<120,axis=1);rr=[{'start_y':a+i,'end_y':a+j-1,'length':j-i,'spaces':(j-i)/u}for i,j in runs(ink)];rows.append({'x':x,'runs':rr});print(x,json.dumps(rr))
(OUT/'joined-stroke-probe.json').write_text(json.dumps({'head':h,'unit':u,'rows':rows,'candidate_not_modified':True},indent=2));cv2.imwrite(str(OUT/'joined-stroke-source.png'),cv2.resize(g[a:b,round(cx-1.7*u):round(cx+1.7*u)],None,fx=5,fy=5,interpolation=cv2.INTER_NEAREST))
