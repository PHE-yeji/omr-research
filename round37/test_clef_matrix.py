import json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round37/clef-controls';OUT.mkdir(exist_ok=True);sys.path.insert(0,str(ROOT/'round37'));from source_clef_context import read,CODES
rows=[];unit=20;staff={'points':[{'source_lines':[[30,140+20*j]for j in range(5)]},{'source_lines':[[350,140+20*j]for j in range(5)]}]}
for name in ['Bravura.otf','Leland.otf']:
    font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),80)
    for code,line in [(0xe050,2),(0xe062,4),(0xe05c,3),(0xe052,2),(0xe053,2),(0xe064,4),(0xe065,4)]:
        im=Image.new('L',(400,400),255);draw=ImageDraw.Draw(im)
        for j in range(5):draw.line((30,140+20*j,350,140+20*j),fill=0,width=1)
        bbox=font.getbbox(chr(code),anchor='ls');draw.text((120,140+20*(5-line)),chr(code),font=font,fill=0,anchor='ls');point=[120+(bbox[0]+bbox[2])/2,180];result=read(np.asarray(im),staff,point);expected=[CODES[code][0],line,CODES[code][1]];actual=[result.get('sign'),result.get('line'),result.get('octave_change')];passed=result['accepted']and actual==expected
        filename=f'{name}-{code:x}.png';im.save(OUT/filename);rows.append({'font':name,'code':hex(code),'expected':expected,'actual':actual,'accepted':result['accepted'],'passed':passed,'score':result.get('iou'),'margin':result.get('margin')});(OUT/(filename+'.json')).write_text(json.dumps(result,indent=2))
result={'passed':sum(r['passed']for r in rows),'total':len(rows),'all_passed':all(r['passed']for r in rows),'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
