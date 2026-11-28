import json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_structural_beam_numerals import read as digits,actual_signs
OUT=ROOT/'round60/structural-curve-controls-v1';OUT.mkdir(exist_ok=False);records=[]
m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());g=cv2.imread(str(Path(m['pages'][0]['case'])/'source.png'),0);q=json.loads((ROOT/'round60/page1-inventory-v3.json').read_text());c=next(c for c in q['candidates']if c['staff_indices']==[2,3]and c['barlines'][0]['x']==1439);rows=[r for r in c['rows']if r['staff']=='2'];u=19.205557600294412;b=next(b for b in c['source_rails']if set(b['source_role_ids'])=={'h180-filled','h188','h174','h181'});beam={**b['actual_rail'],'id':0,'attack_count':4,'attacks':[{'heads':[{'stem_direction':'up'}]}for _ in range(4)]}
def check(name,image,expected):
 p=digits(image,beam,u,rows,actual_signs(image,rows,u),c['barlines']);passed=p['excluded']==expected;records.append({'name':name,'passed':bool(passed),'excluded':p['excluded'],'maximum':p['largest_supported_glyph_fraction']});cv2.imwrite(str(OUT/(name+'.png')),image);(OUT/(name+'.json')).write_text(json.dumps(p,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True);assert passed,name
check('actual_complete_barline_crossing_curve',g,True)
for fontpath,smufl in [(ROOT/'accidental-cnn/fonts/Bravura.otf',True),(Path('C:/Windows/Fonts/timesi.ttf'),False)]:
 for digit in[2,3,7,9]:
  for x,y in[(1535,1467),(1595,1470)]:
   im=Image.fromarray(g);font=ImageFont.truetype(str(fontpath),round((1.8 if smufl else .9)*u));ch=chr(0xe880+digit)if smufl else str(digit);box=font.getbbox(ch,anchor='ls');ImageDraw.Draw(im).text((x-(box[0]+box[2])/2,y-(box[1]+box[3])/2),ch,font=font,fill=0,anchor='ls');check(f'{fontpath.name}_{digit}_{x}_joined',np.array(im),False)
im=g.copy();cv2.rectangle(im,(1510,1450),(1520,1480),255,-1);check('cut_actual_curve_interior',im,False)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
