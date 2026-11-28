import importlib.util,json,sys,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_owned_beam_numerals import read,templates
spec=importlib.util.spec_from_file_location('slow_numeral_reference',ROOT/'round58/source_owned_beam_numerals_before_fast.py');slow=importlib.util.module_from_spec(spec);spec.loader.exec_module(slow);slow.templates=templates;records=[]
u=20.;beam={'x_start':70.,'x_end':170.,'slope':0.,'intercept':140.,'thickness':5.,'attacks':[{'heads':[{'stem_direction':'up'}]}for _ in range(3)]};blank=np.full((280,260),255,np.uint8);cv2.line(blank,(70,140),(170,140),0,5)
for name,value in [('bare',None),('printed3',3),('printed7',7)]:
    g=blank.copy()
    if value:
        font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),40);ch=chr(0xe880+value);box=font.getbbox(ch);im=Image.fromarray(g);ImageDraw.Draw(im).text((120-(box[0]+box[2])/2,110-(box[1]+box[3])/2),ch,font=font,fill=0);g=np.array(im)
    t=time.time();old=slow.read(g,beam,u,[],[]);oldseconds=time.time()-t;t=time.time();new=read(g,beam,u,[],[]);newseconds=time.time()-t;passed=old['excluded']==new['excluded'];records.append({'name':name,'passed':passed,'old_seconds':oldseconds,'new_seconds':newseconds,'old_excluded':old['excluded'],'new_excluded':new['excluded']});print(json.dumps(records[-1]),flush=True);assert passed
(ROOT/'round58/lazy-numeral-equivalence-final.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'algebraic_basis':'mandatory region minimum cannot increase whole support; candidates below threshold already excluded','records':records},indent=2))
