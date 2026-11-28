import json,sys,cv2,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round45/dot-controls-v5';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round45'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_actual_rests import dot_candidates
load=lambda p:json.loads(Path(p).read_text());plan=load(ROOT/'round45/rest-clock-page2-v2-plan.json');p=plan['proposals'][0];seg=load(ROOT/'round44/entrypoint-final/page-02/augmented-segmentation.json');g=cv2.imread(plan['source_inputs'][0]['path'],0);u=load(ROOT/'round44/entrypoint-final/page-02/beam-graph.json')['unit'];records=[]
for rest in p['source_rests']:
    box=rest['proof']['box'];staff=seg['staffs'][rest['staff_index']];x,y,w,h=box
    notes=[{**r,'physical_staff':seg['staffs'][r['staff_index']]}for r in p['source_rows']]
    dots=dot_candidates(g,box,staff,u,notes);records.append({'name':rest['type']+'_original_undotted','passed':not dots,'candidates':dots})
    for radius in [.15,.2,.25]:
        for dx in [.4,.65,1.0]:
            for dy in [.25,.5,.75]:
                image=g.copy();center=(round(x+w+dx*u),round(y+dy*h));cv2.circle(image,center,round(radius*u),0,-1);added=int(np.sum((image<140)&(g>=140)));name=f'{rest["type"]}_{radius}_{dx}_{dy}'
                if added==0:records.append({'name':name,'skipped':'entire_dot_already_inside_existing_source_ink','added_pixels':0});continue
                dots=dot_candidates(image,box,staff,u,notes);passed=bool(dots);records.append({'name':name,'passed':passed,'candidates':dots,'added_pixels':added})
                if not passed:cv2.imwrite(str(OUT/(name+'.png')),image[y-15:y+h+15,x-15:x+w+40])
tested=[r for r in records if 'passed'in r];result={'passed':sum(r['passed']for r in tested),'total':len(tested),'skipped':len(records)-len(tested),'all_passed':all(r['passed']for r in tested),'records':records};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='records'}));assert result['all_passed']
