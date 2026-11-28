import json,sys,time,copy
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round59'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_owned_dot_quarter import read
from source_backbone_values import read as old_read
from source_backbone_values import stem
OUT=ROOT/'round59/dot-quarter-controls-v2';OUT.mkdir(exist_ok=False)
m=json.loads((ROOT/'round58/actual-complete-schumann/manifest.json').read_text());r=m['pages'][1];case=Path(r['case']);stage=Path(r['candidate_before_complete_lane']).parent
s=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];head=s['heads'][67];staff=s['staffs'][0];g=cv2.imread(str(case/'source.png'),0);proof=read(g,head,staff,u);assert proof
assert old_read(g,head,staff,u,True,'quarter',1)is None
records=[]
def check(name,image,positive=False,h=None,st=None,unit=None):
    t=time.time();p=read(image,h or head,st or staff,unit or u)
    passed=(p is not None)==positive
    row={'name':name,'passed':passed,'accepted':p is not None,'seconds':time.time()-t};records.append(row)
    cv2.imwrite(str(OUT/(name+'.png')),image);(OUT/(name+'.json')).write_text(json.dumps(p,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True);assert passed,name
check('actual_dotted_quarter',g,True)
for scale in [.8,1.2]:
    im=cv2.resize(g,None,fx=scale,fy=scale,interpolation=cv2.INTER_NEAREST);h=copy.deepcopy(head);h['center']=[v*scale for v in h['center']];h['size']=[v*scale for v in h['size']];st=copy.deepcopy(staff)
    for p in st['points']:p['source_lines']=[[x*scale,y*scale]for x,y in p['source_lines']]
    check(f'physical_scale_{scale}_ruler_abstention',im,False,h,st,u*scale)
dot=proof['dot_component']['box'];x,y,w,h=dot
image=g.copy();image[y:y+h,x:x+w]=255;check('erase_actual_dot',image)
image=g.copy();cv2.rectangle(image,(1329,465),(1334,470),0,-1);check('second_independent_dot',image)
image=g.copy();cv2.line(image,(1321,468),(1345,468),0,2);check('dot_joined_to_other_ink',image)
image=g.copy();cv2.rectangle(image,(1291,474),(1303,482),255,-1);check('hollow_or_missing_head_core',image)
image=g.copy();cv2.rectangle(image,(1303,437),(1311,443),255,-1);check('cut_actual_stem',image)
image=g.copy();cv2.rectangle(image,(1311,430),(1324,435),0,-1);check('attached_actual_rail',image)
image=g.copy();cv2.line(image,(1310,435),(1323,445),0,5);check('thick_actual_hook',image)
for name in ['Bravura.otf','Leland.otf']:
    for scale in [.75,1,1.15]:
        font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*u*scale))
        for level in [1,2,3,4]:
            ch=chr(0xe240+2*(level-1));box=font.getbbox(ch,anchor='ls');im=Image.fromarray(g);ImageDraw.Draw(im).text((proof['stem']['x'],proof['stem']['free_y']-box[1]),ch,font=font,fill=0,anchor='ls')
            check(f'{name}_{scale}_flag{level}',np.array(im))
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
