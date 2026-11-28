import json,sys,time
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_fast_flags import read
from source_staff_grid_prefix import extend
m=json.loads((ROOT/'round57/actual-complete-schumann/manifest.json').read_text())['pages'][0];case=Path(m['case']);stage=Path(m['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,_=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));u=json.loads((stage/'beam-graph.json').read_text())['unit'];records=[];total=time.time()
for row in json.loads((ROOT/'round58/flag-diagnosis.json').read_text()):
    hid,up=row['id'],row['up'];si=4 if hid in [132,150,154,146]else 5;t=time.time();new=read(g,seg['heads'][hid],seg['staffs'][si],u,up);old=row['proof'];passed=new==old;record={'head':hid,'up':up,'exact_full_result_equal':passed,'seconds':time.time()-t,'old_iou':old['iou'],'new_iou':None if new is None else new['iou']};records.append(record);print(json.dumps(record),flush=True)
    if not passed:(ROOT/f'round58/fast-flag-v2-failure-{hid}-{up}.json').write_text(json.dumps({'old':old,'new':new},indent=2))
assert all(r['exact_full_result_equal']for r in records),records
(ROOT/'round58/fast-flag-equivalence-v2.json').write_text(json.dumps({'all_passed':True,'executions':len(records),'seconds':time.time()-total,'records':records},indent=2))
