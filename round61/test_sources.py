import argparse,json,sys,copy,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round61'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_joint_staff_clock import plan
from source_temporal_notes import read
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();O=R/f'round61/source-controls-{a.shard}-v1';O.mkdir(exist_ok=False)
base=json.loads((R/'round61/page1-joint-plan-v2.json').read_text());args={k:Path(v)for k,v in base['inference_inputs'].items()};candidate=Path(base['candidate']);g=cv2.imread(str(args['image']),0);p=base['proposals'][0];u=p['unit'];cases=[];records=[]
im=g.copy();h=next(r['head']for r in p['source_rows']if r['ordinal']==116);x,y=map(round,h['center']);cv2.rectangle(im,(x-15,y-11),(x+15,y+11),255,-1);cases.append(('erase_main_hollow_head',im,None))
im=g.copy();cv2.rectangle(im,(1570,1487),(1580,1500),255,-1);cases.append(('cut_actual_beam',im,None))
im=g.copy();cv2.rectangle(im,(1680,1518),(1685,1534),255,-1);cases.append(('erase_flag_stem_connection',im,None))
im=g.copy();cv2.rectangle(im,(1710,1680),(1713,1694),255,-1);cases.append(('cut_lower_actual_stem',im,None))
im=g.copy();x,y,w,h=p['source_rest_targets'][0]['source_proof']['box'];cv2.rectangle(im,(x-2,y-2),(x+w+2,y+h+2),255,-1);cases.append(('erase_source_upper_rest',im,None))
im=g.copy();h=p['source_graces'][0]['head'];x,y=map(round,h['center']);cv2.rectangle(im,(x-11,y-9),(x+11,y+9),255,-1);cases.append(('erase_true_grace_body',im,None))
im=g.copy();cv2.line(im,(1845,1570),(1845,1640),0,3);cv2.ellipse(im,(1835,1640),(10,7),-20,0,360,0,-1);cases.append(('new_unsegmented_actual_stem',im,None))
im=Image.fromarray(g);font=ImageFont.truetype(str(R/'accidental-cnn/fonts/Bravura.otf'),round(1.8*u));ch=chr(0xe887);b=font.getbbox(ch,anchor='ls');ImageDraw.Draw(im).text((1535-(b[0]+b[2])/2,1467-(b[1]+b[3])/2),ch,font=font,fill=0,anchor='ls');cases.append(('printed7_joined_curve',np.array(im),None))
for name,ordinal,kind in [('grace_with_existing_tie',120,'tie'),('moved_regular_with_existing_tie',119,'tie'),('wrong_grace_accidental',120,'alter')]:
 root=ET.parse(candidate).getroot();node=read(root)[ordinal]['node']
 if kind=='tie':ET.SubElement(node,'tie',type='start')
 else:ET.SubElement(node.find('pitch'),'alter').text='1'
 cases.append((name,None,root))
for name,im,root in cases[a.shard::2]:
 aa=args.copy();cc=candidate
 if im is not None:path=O/(name+'.png');cv2.imwrite(str(path),im);aa['image']=path
 if root is not None:cc=O/(name+'-input.musicxml');ET.ElementTree(root).write(cc,encoding='utf-8',xml_declaration=True)
 q=plan(**aa,candidate=cc);(O/(name+'.json')).write_text(json.dumps(q,indent=2));passed=not q['proposals'];records.append({'name':name,'passed':passed,'reviews':[r['reason']for r in q['review']]});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert passed,name
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
