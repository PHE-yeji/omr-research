import argparse,copy,json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round54'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_open_tie_curve import read
from source_tie_sign_exclusion import read as exclude
ap=argparse.ArgumentParser();ap.add_argument('--side',choices=['start','stop'],required=True);a=ap.parse_args();OUT=ROOT/f'round54/scaled-sign-controls-{a.side}';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round54/document-tie-plan-v4.json').read_text());p=base['proposals'][0][a.side];case=Path(base['pages'][p['page']-1]['case']);g=cv2.imread(str(case/'source.png'),0);seg=json.loads((case/'segmentation.json').read_text());staff=seg['staffs'][p['assignment']['staff_index']];head=p['assignment']['head'];u=p['source_arc']['unit'];records=[]
for scale in [.8,1,1.2]:
    im=cv2.resize(g,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA if scale<1 else cv2.INTER_CUBIC);st=copy.deepcopy(staff);h=copy.deepcopy(head);h['center']=[v*scale for v in h['center']];h['size']=[v*scale for v in h['size']]
    for pt in st['points']:pt['source_lines']=[[x*scale,y*scale]for x,y in pt['source_lines']]
    r=read(im,h,st,u*scale,a.side);passed=r['accepted'];records.append({'name':'real_arc_rescaled_'+str(scale),'passed':passed,'result':r});assert passed
for fontname in ['Bravura.otf','Leland.otf']:
    for scale in [.8,1,1.2]:
        for gap in [.25,1.5]:
            for name,code in [('flat',0xe260),('natural',0xe261),('sharp',0xe262),('double_sharp',0xe263),('double_flat',0xe264)]:
                hx,hy=head['center'];font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/fontname),round(4*u*scale));ch=chr(code);box=font.getbbox(ch,anchor='ls');im=Image.fromarray(g);ImageDraw.Draw(im).text((hx-gap*u-box[2],hy),ch,font=font,fill=0,anchor='ls');r=exclude(np.array(im),head,staff,u,min(pt['source_lines'][0][0]for pt in staff['points']));passed=r is None or not r['accepted'];record={'name':f'{fontname}_{scale}_{gap}_{name}','passed':passed,'source_support':None if r is None else r['largest_supported_glyph_ink_fraction']};records.append(record);(OUT/'progress.json').write_text(json.dumps(records,indent=2));assert passed,record
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'actual_rescaled_arcs':3,'injected_supported_sign_cases':60,'records':records},indent=2));print('passed',len(records))
