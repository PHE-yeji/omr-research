import hashlib,json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round40';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_shared_clock import open_value,physical_roles
from source_backbone_values import stem
from octave_lines import staff_lines
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen=load(ROOT/'round39/stack-final-frozen.json');assert len(frozen)==153 and all(sha(r['path'])==r['sha256']for r in frozen)
(OUT/'prior-verification.json').write_text(json.dumps({'previous_goal_turn':'progress','all153_current_hashes_match':True,'goal_complete':False},indent=2))
run=ROOT/'round39/entrypoint-final';case=run/'baseline/page-02';folder=run/'page-02';g=cv2.imread(str(case/'source.png'),0);seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];h=seg['heads'][258];print('head',h,'u',u,'staff',staff_lines(seg['staffs'][1],h['center'][0]));x,y=h['center'];box=[round(x-2*u),round(y-2*u),round(x+2*u),round(y+2*u)];xa,ya,xb,yb=box;patch=g[ya:yb,xa:xb];cv2.imwrite(str(OUT/'merged-original.png'),cv2.resize(patch,None,fx=6,fy=6,interpolation=cv2.INTER_NEAREST))
raw=(patch<140).astype('uint8')*255;wide=(g[ya:yb,round(x-5*u):round(x+5*u)]<140).astype('uint8')*255;lines=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((1,round(3*u)),np.uint8));removed=[]
for yy in range(len(raw)):
    if np.count_nonzero(lines[yy])>3*u:raw[yy]=0;removed.append(ya+yy)
cv2.imwrite(str(OUT/'merged-staff-cleaned.png'),cv2.resize(255-raw,None,fx=6,fy=6,interpolation=cv2.INTER_NEAREST))
for yy in range(round(y-u),round(y+1.6*u)):
    row=[]
    for xx in range(round(x-.8*u),round(x+1.1*u)):
        row.append('#'if g[yy,xx]<140 else'.')
    print(yy,''.join(row))
font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(4*u))
for code in [0xe0a2,0xe0a3,0xe0a4]:
    canvas=Image.new('L',(100,100),255);draw=ImageDraw.Draw(canvas);glyph=chr(code);bbox=font.getbbox(glyph,anchor='ls');draw.text((30,50),glyph,font=font,fill=0,anchor='ls');im=np.asarray(canvas);cv2.imwrite(str(OUT/f'glyph-{code:x}.png'),cv2.resize(im,None,fx=3,fy=3));print('glyph',hex(code),'box',bbox)
(OUT/'merged-probe.json').write_text(json.dumps({'head':h,'unit':u,'crop_box':box,'removed_staff_rows':removed},indent=2))
