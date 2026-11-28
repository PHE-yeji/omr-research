import argparse,json,sys,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_owned_beam_numerals import read,actual_signs
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);ap.add_argument('--version',default='v7');a=ap.parse_args();OUT=ROOT/f'round58/numeral-controls-{a.shard}-{a.version}';OUT.mkdir(exist_ok=False);b=json.loads((ROOT/'round58/page1-role-plan-v10.json').read_text());original=cv2.imread(b['inference_inputs']['image'],0);records=[];u=20.;beam={'x_start':70.,'x_end':170.,'slope':0.,'intercept':140.,'thickness':5.,'attacks':[{'heads':[{'stem_direction':'up'}]}for _ in range(3)]}
def check(name,g,bb,unit,heads,expected):
    p=read(g,bb,unit,heads,[]);passed=p['excluded']==expected;records.append({'name':name,'passed':passed,'excluded':p['excluded'],'maximum':p['largest_supported_glyph_fraction']});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True)
    if not passed:cv2.imwrite(str(OUT/(name+'.png')),g);(OUT/(name+'.json')).write_text(json.dumps(p,indent=2))
    assert passed,name
# No source notehead or accidental exclusions in synthetic tests. The printed
# numeral touches a curve, and independent2–9 must still cause abstention.
direction=['up','down'][a.shard];bb=dict(beam);bb['attacks']=[{'heads':[{'stem_direction':direction}]}for _ in range(3)];blank=np.full((280,260),255,np.uint8);cv2.line(blank,(70,140),(170,140),0,5);center=110 if direction=='up'else 170;check('bare_beam',blank,bb,u,[],True)
for fname in ['Bravura.otf','Leland.otf','MScore.otf','timesi.ttf','timesbi.ttf']:
    path=ROOT/'accidental-cnn/fonts'/fname if fname.endswith('.otf')else Path('C:/Windows/Fonts')/fname
    for scale in [.8,1.,1.2]:
        font=ImageFont.truetype(str(path),round((2 if fname.endswith('.otf')else 1.3)*u*scale))
        for value in range(2,10):
            ch=chr(0xe880+value)if fname.endswith('.otf')else str(value);box=font.getbbox(ch);w,h=box[2]-box[0],box[3]-box[1]
            if not .35*u<w<1.4*u or not .65*u<h<1.9*u:continue
            im=Image.fromarray(blank);x=120-(box[0]+box[2])/2;y=center-(box[1]+box[3])/2;ImageDraw.Draw(im).text((x,y),ch,font=font,fill=0);g=np.array(im);yy=round(y+box[1]+2);curve=np.array([[xx,round(yy+.002*(xx-120)**2)]for xx in range(65,176)],np.int32);cv2.polylines(g,[curve],False,0,3);check(f'{fname}_{scale}_{value}',g,bb,u,[],False)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
