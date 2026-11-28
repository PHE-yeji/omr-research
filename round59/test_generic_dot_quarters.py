import json,sys,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round59'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_owned_dot_quarter import read
OUT=ROOT/'round59/generic-dot-controls-v2';OUT.mkdir(exist_ok=False);records=[]
for unit in [16,20,24]:
 for name in ['Bravura.otf','Leland.otf']:
  for up in [True,False]:
   for kind,code in [('filled',0xe0a4),('half',0xe0a3)]:
    t=time.time();im=Image.new('L',(700,700),255);draw=ImageDraw.Draw(im);ys=[300+i*unit for i in range(5)]
    for y in ys:draw.line((50,y,650,y),fill=0,width=1)
    cx,cy=300,300-.5*unit;font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*unit));ch=chr(code);bbox=font.getbbox(ch,anchor='ls')
    glyph=Image.new('L',(150,150),255);ImageDraw.Draw(glyph).text((30,70),ch,font=font,fill=0,anchor='ls');a=np.array(glyph)<140;yy,xx=np.where(a);a=a[yy.min():yy.max()+1,xx.min():xx.max()+1];h,w=a.shape;left,top=round(cx-w/2),round(cy-h/2)
    raw=np.array(im);region=raw[top:top+h,left:left+w];region[a]=0;im=Image.fromarray(raw);draw=ImageDraw.Draw(im);sx=left+w-1 if up else left;fy=cy+(-2.5 if up else 2.8)*unit;draw.line((sx,round(cy),sx,round(fy)),fill=0,width=2)
    dx,dy=round(cx+1.1*unit),round(cy-.5*unit);radius=round(.16*unit);draw.ellipse((dx-radius,dy-radius,dx+radius,dy+radius),fill=0)
    head={'center':[left+w/2,top+h/2],'size':[w,h]};staff={'points':[{'source_lines':[[x,y]for y in ys]}for x in[50,650]]};image=np.array(im);p=read(image,head,staff,unit);passed=(p is not None)==(kind=='filled');key=f'{name}_{unit}_{up}_{kind}';row={'name':key,'passed':passed,'accepted':p is not None,'seconds':time.time()-t};records.append(row);im.save(OUT/(key+'.png'));(OUT/(key+'.json')).write_text(json.dumps(p,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True);assert passed,key
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
