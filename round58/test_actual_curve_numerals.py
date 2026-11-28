import json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_owned_beam_numerals import read
b=json.loads((ROOT/'round58/page1-role-plan-v18.json').read_text());q=next(q for q in b['proposals']if q['measure']==11);g=cv2.imread(b['inference_inputs']['image'],0);u=q['unit'];OUT=ROOT/'round58/actual-curve-numeral-controls';OUT.mkdir(exist_ok=False);records=[]
for ids,x,y in [(['h146-up','h151'],365,1947),(['h96-filled','h107'],514,2306)]:
    rail=next(r for r in q['source_rails']if r['source_role_ids']==ids);beam={**rail['actual_rail'],'attacks':[{'heads':[{'stem_direction':'up'}]}for _ in ids]}
    p=read(g,beam,u,q['source_rows']);assert p['excluded'];records.append({'name':f'{ids[0]}_actual_curve','passed':True})
    for name in ['Bravura.otf','timesi.ttf']:
      font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name if name.endswith('.otf')else Path('C:/Windows/Fonts')/name),round((2 if name.endswith('.otf')else 1.3)*u))
      for value in [2,3,7,9]:
        ch=chr(0xe880+value)if name.endswith('.otf')else str(value);box=font.getbbox(ch);im=Image.fromarray(g);ImageDraw.Draw(im).text((x-(box[0]+box[2])/2,y-(box[1]+box[3])/2),ch,font=font,fill=0);a=np.array(im);p=read(a,beam,u,q['source_rows']);case=f'{ids[0]}_{name}_{value}';passed=not p['excluded'];records.append({'name':case,'passed':passed,'maximum':p['largest_supported_glyph_fraction']});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True)
        if not passed:cv2.imwrite(str(OUT/(case+'.png')),a);(OUT/(case+'.json')).write_text(json.dumps(p,indent=2))
        assert passed,case
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
