import json,sys,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round56'))
from source_beam_digit_exclusion import read
OUT=ROOT/'round56/joined-digit-controls';OUT.mkdir(exist_ok=False)
p=json.loads((ROOT/'round56/page1-clock-plan-v4.json').read_text());original=cv2.imread(p['inference_inputs']['image'],0);records=[]
def check(name,g,b,u,expected):
    r=read(g,b,u);passed=r['excluded']==expected
    records.append({'name':name,'passed':passed,'excluded':r['excluded'],'max_fraction':r['largest_supported_glyph_fraction']})
    (OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True)
    if not passed:
        cv2.imwrite(str(OUT/(name+'.png')),g);(OUT/(name+'.json')).write_text(json.dumps(r,indent=2))
    assert passed,name
for q in p['proposals']:
    b=q['source_full_beam_groups'][0]['source_rail_group'];u=q['unit']
    check(f'actual_m{q["measure"]}',original,b,u,True)
# Synthetic actual ink is deliberately connected: the same glyph meets a
# smooth curve. No connected-component separation or expected ratio is used.
u=20.;b={'x_start':70.,'x_end':170.,'slope':0.,'intercept':140.,'attacks':[{'heads':[{'stem_direction':'up'}]}for _ in range(3)]}
for direction in ['up','down']:
    bb=dict(b);bb['attacks']=[{'heads':[{'stem_direction':direction}]}for _ in range(3)]
    center=110 if direction=='up'else 170
    blank=np.full((280,260),255,np.uint8);cv2.line(blank,(70,140),(170,140),0,5)
    check(f'{direction}_bare_beam',blank,bb,u,True)
    for fontname in ['Bravura.otf','Leland.otf','MScore.otf','timesi.ttf','timesbi.ttf']:
        path=ROOT/'accidental-cnn/fonts'/fontname if fontname.endswith('.otf')else Path('C:/Windows/Fonts')/fontname
        if not path.exists():continue
        for scale in [.8,1.,1.2]:
            size=round((2 if fontname.endswith('.otf')else 1.3)*u*scale);font=ImageFont.truetype(str(path),size)
            for value in range(2,10):
                ch=chr(0xe880+value)if fontname.endswith('.otf')else str(value);box=font.getbbox(ch);w,h=box[2]-box[0],box[3]-box[1]
                if not .35*u<w<1.4*u or not .65*u<h<1.9*u:continue
                im=Image.fromarray(blank);d=ImageDraw.Draw(im);x=120-(box[0]+box[2])/2;y=center-(box[1]+box[3])/2
                d.text((x,y),ch,font=font,fill=0)
                # Join the top of the glyph to an actual long curve.
                yy=round(y+box[1]+2);curve=np.array([[xx,round(yy+.002*(xx-120)**2)]for xx in range(65,176)],np.int32)
                g=np.array(im);cv2.polylines(g,[curve],False,0,3)
                check(f'{direction}_{fontname}_{scale}_{value}',g,bb,u,False)
(OUT/'results.json').write_text(json.dumps({'passed':len(records),'all_passed':True,'records':records},indent=2))
