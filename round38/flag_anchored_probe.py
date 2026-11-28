"""Probe full physical-size SMuFL flags at actual stem endpoints."""
import json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round38';sys.path.insert(0,str(ROOT/'scripts'));from octave_lines import staff_lines
data=json.loads((OUT/'ambiguous-value-probe.json').read_text());target=next(r for r in data if r['label']==12 and r['token']['token_index']==360);stem=target['possible_values'][0]['stem'];gray=cv2.imread(str(ROOT/'round36/entrypoint-final/baseline/page-01/source.png'),0);seg=json.loads((ROOT/'round36/entrypoint-final/page-01/augmented-segmentation.json').read_text());staff=seg['staffs'][target['staff_index']];u=19.129643083592896;cx=stem['x'];fy=stem['free_y'];hy=stem['head_y'];xa,xb,ya,yb=round(cx-.2*u),round(cx+2*u),round(fy-.3*u),round(hy-.45*u);actual=(gray[ya:yb,xa:xb]<140).astype('uint8');mask=np.ones_like(actual)
for col in range(actual.shape[1]):
    for y in staff_lines(staff,xa+col):mask[max(0,round(y-.12*u)-ya):min(len(mask),round(y+.12*u)+1-ya),col]=0
mask[:,max(0,round(cx-.16*u)-xa):round(cx+.16*u)-xa+1]=0;rows=[]
sheet=Image.new('L',(480,220),255);draw=ImageDraw.Draw(sheet)
for fi,name in enumerate(['Bravura.otf','Leland.otf']):
    font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*u))
    for level in [1,2,3]:
        code=0xe240+2*(level-1);best=None
        draw.text((40+140*(level-1),30+100*fi),chr(code),font=font,fill=0,anchor='ls');draw.text((40+140*(level-1),5+100*fi),str(level),fill=0)
        for dx in range(-3,4):
            for dy in range(-4,5):
                im=Image.new('L',(xb-xa,yb-ya),255);ImageDraw.Draw(im).text((cx-xa+dx,fy-ya+dy),chr(code),font=font,fill=0,anchor='ls');wanted=(np.asarray(im)<140).astype('uint8')*mask;observed=actual*mask;intersection=np.sum((wanted>0)&(observed>0));iou=float(intersection/max(1,np.sum((wanted>0)|(observed>0))));row={'font':name,'level':level,'dx':dx,'dy':dy,'iou':iou}
                if best is None or iou>best['iou']:best=row
        rows.append(best)
sheet.save(OUT/'generic-flags.png');(OUT/'anchored-flag-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
