"""A visible tuplet numeral invalidates the ordinary beam-clock transaction."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--legacy',action='store_true')
ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
if a.legacy:from source_crossstaff_clock import plan
else:from source_crossstaff_clock_v2 import plan
case=ROOT/'round73/copisteria-first-v1/jiewo/page-04'
base=ROOT/'round74/lyric-candidates-v1/jiewo/page-04/candidate.musicxml'
seg=ROOT/'round72/homr-first-v1/jiewo/page-04/segmentation.json'
gray=cv2.imread(str(case/'source.png'),0)
positive=plan(case,base,seg)
bar=next(p for p in positive['proposals']if p['measure']==3)
b=bar['source_beams'][0];rail=b['source_rail_and_contacts']['complete_rail_proof']['actual_rails'][0]
x0,y0,_,_=b['crop'];x=(rail['x_start']+rail['x_end'])/2+x0
y=rail['slope']*(x-x0)+rail['intercept']+y0;u=rail['unit']
image=Image.fromarray(gray);draw=ImageDraw.Draw(image)
font=ImageFont.truetype('C:/Windows/Fonts/timesi.ttf',round(1.6*u))
box=draw.textbbox((0,0),'3',font=font)
tx,ty=round(x-(box[2]-box[0])/2),round(y-1.7*u-(box[3]-box[1])/2)
draw.text((tx-box[0],ty-box[1]),'3',font=font,fill=0)
modified=np.array(image);image.save(a.out/'counterexample-source.png')
q=plan(case,base,seg,gray=modified)
checks=[{'name':'ordinary-source-clock-is-proposed','passed':any(p['measure']==3 for p in positive['proposals'])},
        {'name':'printed-three-vetoes-ordinary-clock','passed':not any(p['measure']==3 for p in q['proposals'])}]
(a.out/'plan.json').write_text(json.dumps(q,indent=2))
result={'checks':checks,'all_passed':all(c['passed']for c in checks)}
(a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
assert result['all_passed']
