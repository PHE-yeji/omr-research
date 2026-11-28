import argparse,json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round56'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_bare_stem_value import read
from source_adjacent_whole import templates as bodies,read as pair_read
ap=argparse.ArgumentParser();ap.add_argument('--up',type=int,choices=[0,1],required=True);a=ap.parse_args();OUT=ROOT/f'round56/flag-exclusion-{a.up}';OUT.mkdir(exist_ok=False);u=20.;cx,cy=250,400;g=np.full((650,650),255,np.uint8);staff={'points':[{'source_lines':[[x,y]for y in [270,290,310,330,350]]}for x in [100,550]]}
for y in [270,290,310,330,350]:cv2.line(g,(100,y),(550,y),0,2)
for kind,scale,x in [('filled',.95,cx),('whole',1.05,cx+30)]:
    t=next(t for t in bodies(u)if t['kind']==kind and t['scale']==scale and t['font']=='Leland.otf')['ink'];h,w=t.shape;g[cy-h//2:cy-h//2+h,x-w//2:x-w//2+w][t>0]=0
up=bool(a.up);sx=cx+(11 if up else -11);fy=cy+(-70 if up else 70);cv2.line(g,(sx,cy),(sx,fy),0,2);blob={'center':[cx+15,cy],'size':[52,20]};pair=pair_read(g,blob,u);assert pair is not None;head=next(t['head']for t in pair['bodies']if t['kind']=='filled');plain=read(g,head,staff,u,pair['bodies']);assert plain is not None;ss=plain['stem'];sx,fy=ss['x'],ss['free_y'];records=[{'name':'synthetic_bare_quarter_positive','passed':True}]
for name in ['Bravura.otf','Leland.otf','MScore.otf']:
    for scale in [.75,.9,1.05]:
        font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*u*scale))
        for level in [1,2,3,4]:
            ch=chr(0xe240+2*(level-1)+(0 if up else 1));box=font.getbbox(ch,anchor='ls');im=Image.fromarray(g);ImageDraw.Draw(im).text((sx,fy-(box[1]if up else box[3])),ch,font=font,fill=0,anchor='ls');image=np.array(im);result=read(image,head,staff,u,pair['bodies']);row={'name':f'{name}_{scale}_level{level}','passed':result is None,'quarter_accepted':result is not None};records.append(row);cv2.imwrite(str(OUT/(row['name']+'.png')),image);(OUT/'progress.json').write_text(json.dumps(records,indent=2));assert row['passed'],row
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'injected_supported_flags':36,'bare_quarter_positives':1,'records':records},indent=2));print('passed',len(records))

