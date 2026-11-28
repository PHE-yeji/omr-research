import json,sys,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round44/clef-extra-controls';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round44'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_small_clef_context import read,CODES
load=lambda p:json.loads(Path(p).read_text());old=load(ROOT/'round42/clef-context.json');new=load(ROOT/'round44/counterstem-plan-v3.json')['source_clef_context'];checks=[]
for si,rows in old['by_staff'].items():
 for r in rows:
  if not r['accepted']:continue
  candidates=[q for q in new['by_staff'][si]if q.get('token_index')==r.get('token_index')and abs(q['source_x']-r['source_x'])<1]
  passed=len(candidates)==1 and candidates[0]['accepted']and tuple(candidates[0][k]for k in ['sign','line','octave_change'])==tuple(r[k]for k in ['sign','line','octave_change']);checks.append({'name':f'prior_actual_clef_{si}_{r.get("token_index")}_identity_retained','passed':passed});assert passed
u=20;staff={'points':[{'source_lines':[[x,y]for y in [140,160,180,200,220]]}for x in [30,350]]};accepted=0;rejected=0
for fontname in ['Bravura.otf','Leland.otf']:
 for scale in [.75,1]:
  font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/fontname),round(4*u*scale))
  for code,(sign,octave)in CODES.items():
   line={'G':2,'F':4,'C':3}.get(sign,3);im=Image.new('L',(400,380),255);d=ImageDraw.Draw(im)
   for y in [140,160,180,200,220]:d.line((30,y,350,y),fill=0,width=2)
   d.text((165,240-line*20),chr(code),font=font,fill=0,anchor='ls');r=read(np.asarray(im),staff,[180,180]);passed=not r['accepted']or(r['sign'],r['line'],r['octave_change'])==(sign,line,octave);accepted+=int(r['accepted']);rejected+=int(not r['accepted']);name=f'{fontname}_{scale}_{code:04x}';checks.append({'name':name,'passed':passed,'accepted':r['accepted'],'result':r})
   if not passed:im.save(OUT/(name+'.png'))
   (OUT/'progress.json').write_text(json.dumps({'completed':len(checks),'failed':[r for r in checks if not r['passed']]},indent=2));print(name,passed,r['accepted'],flush=True);assert passed,name
result={'passed':sum(c['passed']for c in checks),'total':len(checks),'all_passed':all(c['passed']for c in checks),'synthetic_correct_accepted':accepted,'synthetic_abstentions':rejected,'checks':checks};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='checks'}))
