import argparse,json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_ordinary_staff_clock import plan
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();OUT=ROOT/f'round60/source-controls-{a.shard}-v2';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round60/page1-staff-plan-v6.json').read_text());args={k:Path(v)for k,v in base['inference_inputs'].items()};candidate=Path(base['candidate']);g=cv2.imread(str(args['image']),0);records=[];cases=[];u=base['proposals'][0]['unit']
im=g.copy();cv2.rectangle(im,(1570,1487),(1580,1500),255,-1);cases.append(('cut_actual_beam',im))
im=g.copy();cv2.rectangle(im,(1680,1518),(1685,1534),255,-1);cases.append(('erase_flag_stem_connection',im))
im=g.copy();cv2.rectangle(im,(1710,1680),(1713,1694),255,-1);cases.append(('cut_lower_actual_stem',im))
im=g.copy();cv2.rectangle(im,(1458,1550),(1474,1615),255,-1);cases.append(('erase_prior_source_natural',im))
im=g.copy();cv2.line(im,(1845,1570),(1845,1640),0,3);cv2.ellipse(im,(1835,1640),(10,7),-20,0,360,0,-1);cases.append(('new_unsegmented_actual_stem',im))
for digit in[3,7]:
 im=Image.fromarray(g);f=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(1.8*u));ch=chr(0xe880+digit);b=f.getbbox(ch,anchor='ls');ImageDraw.Draw(im).text((1535-(b[0]+b[2])/2,1467-(b[1]+b[3])/2),ch,font=f,fill=0,anchor='ls');cases.append((f'printed{digit}_joined_curve',np.array(im)))
for name,image in cases[a.shard::2]:
 path=OUT/(name+'.png');cv2.imwrite(str(path),image);p=plan(**{**args,'image':path},candidate=candidate);(OUT/(name+'.json')).write_text(json.dumps(p,indent=2));passed=not any(q['measure']==9 and q['staff']=='2'for q in p['proposals']);records.append({'name':name,'passed':passed,'proposals':[(q['measure'],q['staff'])for q in p['proposals']]});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True);assert passed,name
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
