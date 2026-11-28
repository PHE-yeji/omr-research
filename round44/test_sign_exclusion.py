import json,sys,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round44/sign-controls';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round44'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_sign_exclusion import read,CODES
load=lambda p:json.loads(Path(p).read_text());p=load(ROOT/'round44/next-source44-physical-inventory.json');seg=load(ROOT/'round43/entrypoint-final/page-03/augmented-segmentation.json');g=cv2.imread(str(ROOT/'round43/entrypoint-final/baseline/page-03/source.png'),0);u=19.20551819813619;records=[];skips=[]
def save():
 (OUT/'progress.json').write_text(json.dumps({'tested':len(records),'failed':[r for r in records if not r['passed']],'skips':skips},indent=2))
for hid in [73,106,72,116]:
 row=next(r for r in p['source_rows']if r['head_id']==hid);head=row['head'];staff=seg['staffs'][row['staff_index']];base=read(g,head,staff,u,p['source_barlines'][0]['x']);assert base and base['accepted'];records.append({'name':f'original_blank_{hid}','passed':True,'maximum_support':base['largest_supported_glyph_ink_fraction']})
 for fontname in ['Bravura.otf','Leland.otf']:
  for scale in [.8,1,1.2]:
   font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/fontname),round(4*u*scale))
   for kind,code in CODES.items():
    for gap in [.2,1,2.5]:
     for dy in [-.4,0,.4]:
      ch=chr(code);box=font.getbbox(ch,anchor='rs');origin=(round(head['center'][0]-gap*u),round(head['center'][1]+dy*u))
      name=f'{hid}_{fontname}_{scale}_{kind}_{gap}_{dy}'
      if origin[0]+box[0]<p['source_barlines'][0]['x']+.15*u:skips.append(name);continue
      im=Image.fromarray(g);ImageDraw.Draw(im).text(origin,ch,font=font,fill=0,anchor='rs');r=read(np.asarray(im),head,staff,u,p['source_barlines'][0]['x']);passed=r is None or not r['accepted'];record={'name':name,'passed':passed,'maximum_support':None if r is None else r['largest_supported_glyph_ink_fraction']};records.append(record)
      if not passed:
       im.save(OUT/(name+'.png'));(OUT/(name+'.json')).write_text(json.dumps(r,indent=2))
      if len(records)%25==0:save();print(json.dumps({'tested':len(records),'failed':sum(not r['passed']for r in records)}),flush=True)
 hx,hy=head['center'];a=g.copy();a[round(hy-.7*u):round(hy+.7*u),round(hx-.8*u):round(hx+.8*u)]=255;r=read(a,head,staff,u,p['source_barlines'][0]['x']);records.append({'name':f'erased_head_{hid}_abstains','passed':r is None or not r['accepted']});save()
result={'passed':sum(r['passed']for r in records),'total':len(records),'all_passed':all(r['passed']for r in records),'records':records,'geometrically_outside_source_bar_placements_not_tested':skips,'all_classes_all_fonts_scales_and_tight_wide_slots':True};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k in ['passed','total','all_passed']}))
