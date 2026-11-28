import copy,json,sys,cv2
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round44/key-controls';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round44'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_header_key import read
load=lambda p:json.loads(Path(p).read_text());g=cv2.imread(str(ROOT/'round43/entrypoint-final/baseline/page-03/source.png'),0);seg=load(ROOT/'round43/entrypoint-final/page-03/augmented-segmentation.json');ctx=load(ROOT/'round44/diagnostic-context.json');u=19.20551819813619;checks=[]
for si in [6,7]:
 cp=ctx['by_staff'][str(si)][0];staff=seg['staffs'][si];r=read(g,staff,cp,seg['heads'],u);assert r and r['fifths']==4;checks.append({'name':f'actual_staff{si}_physical_FCGD','passed':True})
 for j,gg in enumerate(r['source_glyphs']):
  x,y,w,h=gg['box'];a=g.copy();a[y-1:y+h+1,x-1:x+w+1]=255;v=read(a,staff,cp,seg['heads'],u);passed=v is None or v['fifths']!=4;checks.append({'name':f'staff{si}_erase_key_glyph{j}_cannot_keep_four','passed':passed});assert passed
  if j==0:
   b=a.copy();b[y+round(.5*u):y+round(.5*u)+h,x:x+w]=g[y:y+h,x:x+w];v=read(b,staff,cp,seg['heads'],u);passed=v is None or v['fifths']!=4;checks.append({'name':f'staff{si}_shift_first_key_pitch_rejects_FCGD','passed':passed});assert passed
   im=Image.fromarray(a);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(4*u));ImageDraw.Draw(im).text((x,gg['pitch_y']),chr(0xe261),font=font,fill=0,anchor='ls');v=read(__import__('numpy').asarray(im),staff,cp,seg['heads'],u);passed=v is None or v['fifths']!=4;checks.append({'name':f'staff{si}_natural_replaces_sharp_rejects_key4','passed':passed});assert passed
(OUT/'results.json').write_text(json.dumps({'passed':len(checks),'total':len(checks),'all_passed':True,'checks':checks},indent=2));print(json.dumps({'passed':len(checks),'all_passed':True}))
