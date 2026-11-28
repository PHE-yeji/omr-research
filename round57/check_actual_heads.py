import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round57'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_nonhead_curve import read as nonhead
from source_competing_staff_shapes import read as shapes
from source_staff_grid_prefix import extend
from octave_lines import staff_lines
m=json.loads((ROOT/'round56/actual-complete-schumann/manifest.json').read_text());out=[]
for row in m['pages']:
    case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,_=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));u=json.loads((stage/'beam-graph.json').read_text())['unit'];records=[]
    for hid,h in enumerate(seg['heads']):
        x,y=h['center'];si=min(range(len(seg['staffs'])),key=lambda i:abs(np.mean(staff_lines(seg['staffs'][i],x))-y));staff=seg['staffs'][si];r=nonhead(g,h,staff,u);ss=[s for s in shapes(g,h,staff,u)if s['accepted']and np.hypot(*(np.array(s['center'])-h['center']))<.35*u]
        assert not(ss and r['accepted']),(hid,r,ss)
        records.append({'head_id':hid,'positive_existing_body':bool(ss),'nonhead':r['accepted'],'reason':r['reason']})
    out.append({'page':row['page'],'heads':len(records),'positive_bodies':sum(r['positive_existing_body']for r in records),'nonheads':[r['head_id']for r in records if r['nonhead']],'no_positive_body_excluded':True,'records':records});print(json.dumps({k:v for k,v in out[-1].items()if k!='records'}),flush=True)
(ROOT/'round57/actual-head-controls.json').write_text(json.dumps({'all_passed':True,'pages':out},indent=2))
