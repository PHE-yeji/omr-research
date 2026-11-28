import json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_backbone_values import stem
from source_flag_values import read,templates
from accidental_shapes import normalize
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());g=cv2.imread(str(C/'source.png'),0);u=b['unit'];h=s['heads'][120];ss=stem(g,h,u,False)
cv2.imwrite(str(ROOT/'round26/down-flag-source.png'),cv2.resize(g[1385:1488,779:851],None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST))
canvas=Image.new('L',(400,250),255);d=ImageDraw.Draw(canvas);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(4*u))
for i,(name,code)in enumerate([('up',0xe240),('down',0xe241)]):
    box=d.textbbox((0,0),chr(code),font=font);d.text((40+i*160-box[0],70-box[1]),chr(code),font=font,fill=0);d.text((20+i*160,15),str((name,box)),fill=0)
canvas.save(ROOT/'round26/flag-fonts.png');print(ss)
print('original read',read(g,h,s['staffs'][2],u,False))
