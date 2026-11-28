"""Inserted actual signs must veto a guessed key-signature grace pitch."""
import argparse,json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'round70';sys.path[:0]=[str(O),str(R/'round69'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_missing_grace_numbered import plan
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False);load=lambda p:json.loads(Path(p).read_text());p=load(O/'grace-export-controls-v1/plan.json');inputs={k:Path(v)for k,v in p['inference_inputs'].items()};g=cv2.imread(str(inputs['image']),0);u=load(inputs['beam_graph'])['unit'];r=p['proposals'][0]['source_group']['rows'][0];hx,hy=r['head']['center'];rows=[]
for name,code,scale in [('natural',0xe261,1),('sharp',0xe262,1),('double_flat',0xe264,.8)]:
 font=ImageFont.truetype(str(R/'accidental-cnn/fonts/Bravura.otf'),round(4*u*scale));canvas=Image.new('L',(180,200),255);ImageDraw.Draw(canvas).text((60,100),chr(code),font=font,fill=0,anchor='ls');ink=np.asarray(canvas)<140;yy,xx=np.where(ink);crop=ink[yy.min():yy.max()+1,xx.min():xx.max()+1];im=g.copy();x=round(hx-4*u);y=round(hy+(yy.min()-100));patch=im[y:y+crop.shape[0],x:x+crop.shape[1]];patch[crop]=0;image=a.out/(name+'.png');cv2.imwrite(str(image),im);q=plan(**{**inputs,'image':image,'candidate':Path(p['candidate'])});ok=not q['proposals'];rows.append({'case':'unowned_prior_'+name,'passed':ok,'review':q['review']});(a.out/(name+'.json')).write_text(json.dumps(q,indent=2));(a.out/'progress.json').write_text(json.dumps(rows,indent=2));print(rows[-1],flush=True);assert ok
(a.out/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(rows),'rows':rows},indent=2))
