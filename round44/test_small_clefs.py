import json,sys,hashlib
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round44/clef-controls';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round44'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_clef_context import read
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round41/entrypoint-final';g=cv2.imread(str(run/'baseline/page-03/source.png'),0);seg=load(run/'page-03/augmented-segmentation.json');token=load(run/'baseline/page-03/tokens.json')[0][364];staff=seg['staffs'][6];checks=[]
def record(name,r,passed):
 checks.append({'name':name,'passed':bool(passed),'result':r});(OUT/'progress.json').write_text(json.dumps(checks,indent=2));print(name,passed,flush=True)
r=read(g,staff,token['image_coordinates']);record('actual_small_midbar_G2',r,r['accepted']and(r['sign'],r['line'],r['octave_change'])==('G',2,0))
a=g.copy();x,y,w,h=r['box'];a[y-3:y+h+3,x-3:x+w+3]=255
r2=read(a,staff,token['image_coordinates']);record('erase_actual_clef_abstains',r2,not r2['accepted']);cv2.imwrite(str(OUT/'erased.png'),a)
u=20;synthetic={'points':[{'source_lines':[[x,y]for y in [140,160,180,200,220]]}for x in [30,350]]}
for fontname in ['Bravura.otf','Leland.otf']:
 for scale in [.65,.75,.85,1,1.1]:
  for code,sign,line in [(0xe050,'G',2),(0xe062,'F',4),(0xe05c,'C',3)]:
   im=Image.new('L',(400,380),255);d=ImageDraw.Draw(im)
   for sy in [140,160,180,200,220]:d.line((30,sy,350,sy),fill=0,width=2)
   d.text((165,240-line*20),chr(code),font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/fontname),round(4*u*scale)),fill=0,anchor='ls')
   r=read(np.asarray(im),synthetic,[180,180]);name=f'{fontname}_{scale}_{sign}{line}';record(name,r,r['accepted']and(r['sign'],r['line'],r['octave_change'])==(sign,line,0));im.save(OUT/(name+'.png'))
im=Image.new('L',(400,380),255);d=ImageDraw.Draw(im)
for sy in [140,160,180,200,220]:d.line((30,sy,350,sy),fill=0,width=2)
r=read(np.asarray(im),synthetic,[180,180]);record('staff_only_abstains',r,not r['accepted'])
result={'passed':sum(r['passed']for r in checks),'total':len(checks),'all_passed':all(r['passed']for r in checks),'checks':checks};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='checks'}))
