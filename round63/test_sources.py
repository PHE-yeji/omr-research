import argparse,copy,json,sys
from pathlib import Path
import cv2
from PIL import Image,ImageDraw,ImageFont
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round63'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_recovered_chord_clock import plan
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();O=R/f'round63/source-controls-{a.shard}-v1';O.mkdir(exist_ok=False);base=json.loads((R/'round63/page1-plan-v6.json').read_text());args={k:Path(v)for k,v in base['inference_inputs'].items()};g=cv2.imread(str(args['image']),0);records=[];cases=[]
missing=next(r for r in base['proposals'][0]['source_rows']if r['ordinal']is None);x,y=map(round,missing['head']['center']);im=g.copy();cv2.rectangle(im,(x-16,y-12),(x+16,y+12),255,-1);cases.append(('erase_missing_true_chord_head',10,im))
im=g.copy();cv2.rectangle(im,(446,1207),(452,1220),255,-1);cases.append(('cut_missing_chord_common_stem',10,im))
im=g.copy();cv2.line(im,(485,1200),(485,1262),0,3);cv2.ellipse(im,(475,1262),(10,7),-20,0,360,0,-1);cases.append(('new_unsegmented_actual_stem',10,im))
im=g.copy();font=ImageFont.truetype(str(R/'accidental-cnn/fonts/Bravura.otf'),round(4*base['proposals'][0]['unit']));text=chr(0xe261);box=font.getbbox(text,anchor='ls');pil=Image.fromarray(im);ImageDraw.Draw(pil).text((x-35-box[0],y-(box[1]+box[3])/2),text,font=font,fill=0,anchor='ls');cases.append(('new_natural_before_missing_note',10,np.array(pil)))
im=g.copy();r=next(r for r in base['proposals'][1]['source_rows']if r['ordinal']==63);x,y=map(round,r['head']['center']);cv2.rectangle(im,(x-15,y-12),(x+15,y+12),255,-1);cases.append(('erase_actual_retained_single_role',14,im))
for name,measure,image in cases[a.shard::2]:
 path=O/(name+'.png');cv2.imwrite(str(path),image);p=plan(**{**args,'image':path},candidate=base['candidate']);(O/(name+'.json')).write_text(json.dumps(p,indent=2));ok=not any(q['measure']==measure for q in p['proposals']);records.append({'name':name,'passed':ok,'proposals':[q['measure']for q in p['proposals']]});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
