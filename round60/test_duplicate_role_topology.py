"""Source primitive adversary: two actual stems must remain two roles."""
import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_attached_stem_values import read
OUT=ROOT/'round60/duplicate-role-controls';OUT.mkdir(exist_ok=False)
p=json.loads((ROOT/'round60/page1-staff-plan-v6.json').read_text())['proposals'][0];target=next(r for r in p['source_rows']if r['id']==p['duplicate_model_nodes'][0]['same_actual_single_stem_body']);m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=json.loads((stage/'augmented-segmentation.json').read_text());g=cv2.imread(str(case/'source.png'),0);u=p['unit'];staff=seg['staffs'][p['physical_staff_index']];original=read(g,target['head'],staff,u);assert len(original)==1
x,y=target['head']['center'];im=g.copy();sx=round(x+target['head']['size'][0]/2);cv2.line(im,(sx,round(y)),(sx,round(y-3.5*u)),0,2);both=read(im,target['head'],staff,u);accepted=len(both)==2 and {r['stem']['direction']for r in both}=={'up','down'}
cv2.imwrite(str(OUT/'two_actual_stems.png'),im);result={'all_passed':accepted,'passed':int(accepted),'original_actual_roles':original,'two_actual_roles':both,'two_roles_not_a_single_duplicate':True,'candidate_not_modified':True};(OUT/'results.json').write_text(json.dumps(result,indent=2));print('passed',accepted);assert accepted
