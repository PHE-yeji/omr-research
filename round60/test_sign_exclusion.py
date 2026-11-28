import json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_consensus_sign_exclusion import read,CODES
OUT=ROOT/'round60/sign-controls-v1';OUT.mkdir(exist_ok=False)
p=json.loads((ROOT/'round60/page1-staff-plan-v1.json').read_text())['proposals'][0];r=next(r for r in p['source_rows']if r['source_note']['grace']);m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=json.loads((stage/'augmented-segmentation.json').read_text());g=cv2.imread(str(case/'source.png'),0);u=p['unit'];records=[]
def check(name,image,positive):
 q=read(image,r['head'],seg['staffs'][p['physical_staff_index']],u,p['source_barlines'][0]['x'],p['source_rows']);passed=(q is not None and q['accepted'])==positive;records.append({'name':name,'passed':bool(passed),'excluded':q is not None and q['accepted']});cv2.imwrite(str(OUT/(name+'.png')),image);(OUT/(name+'.json')).write_text(json.dumps(q,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True);assert passed,name
check('actual_prior_head_is_not_double_sharp',g,True)
for name in ['Bravura.otf','Leland.otf']:
 for scale in [.8,1,1.2]:
  font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*u*scale))
  for kind,code in CODES.items():
   im=Image.fromarray(g);box=font.getbbox(chr(code),anchor='ls');x=r['head']['center'][0]-.9*u;origin_x=x-(box[0]+box[2])/2;ImageDraw.Draw(im).text((origin_x,r['head']['center'][1]),chr(code),font=font,fill=0,anchor='ls');check(f'{name}_{scale}_{kind}',np.array(im),False)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records,'exact_overprinted_accidental_on_owned_peer_not_certified':True},indent=2))
