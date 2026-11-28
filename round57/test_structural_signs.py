import argparse,json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round57'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_structural_sign_exclusion import read,CODES
from source_staff_grid_prefix import extend
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);ap.add_argument('--version',default='v2');a=ap.parse_args();OUT=ROOT/f'round57/sign-controls-{a.shard}-{a.version}';OUT.mkdir(exist_ok=False);b=json.loads((ROOT/'round56/page1-clock-plan-v5.json').read_text());g=cv2.imread(b['inference_inputs']['image'],0);seg,_=extend(g,json.loads(Path(b['inference_inputs']['segmentation']).read_text()));u=b['proposals'][0]['unit'];c=json.loads((ROOT/'round57/bar18-diagnosis.json').read_text())['source'];records=[]
def check(name,im,r,expected):
    p=read(im,r['head'],seg['staffs'][r['staff_index']],u,c['barlines'][0]['x']);passed=bool(p and p['accepted'])==expected;records.append({'name':name,'passed':passed,'accepted':None if p is None else p['accepted'],'max_support':None if p is None else p['largest_supported_glyph_ink_fraction']});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True)
    if not passed:cv2.imwrite(str(OUT/(name+'.png')),im);(OUT/(name+'.json')).write_text(json.dumps(p,indent=2))
    assert passed,name
for hid in ['h20','h40']:
 r=next(r for r in c['rows']if r['id']==hid);hx,hy=r['head']['center'];check(hid+'_actual',g,r,True)
 cases=[]
 for name in ['Bravura.otf','Leland.otf']:
  for scale in [.8,1.,1.2]:
   for kind,code in CODES.items():
    for gap in [.4,1.2,2.2]:cases.append((name,scale,kind,code,gap))
 for name,scale,kind,code,gap in cases[a.shard::2]:
    font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*u*scale));ch=chr(code);box=font.getbbox(ch,anchor='ls');im=Image.fromarray(g);ImageDraw.Draw(im).text((hx-gap*u-box[2],hy),ch,font=font,fill=0,anchor='ls');check(f'{hid}_{name}_{scale}_{kind}_{gap}',np.array(im),r,False)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
