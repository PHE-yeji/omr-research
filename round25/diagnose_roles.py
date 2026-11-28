import copy,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round25'))
from independent_stem_roles import stem,thin_gap,rails,stack,value
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());g=cv2.imread(str(C/'source.png'),0);u=b['unit'];h=s['heads'][177];q=s['heads'][185];staff=s['staffs'][1];ss=stem(g,h,u,True);ds=stem(g,q,u,False);x,y=q['center'];w,hh=q['size'];xa,xb=x-.7*w,x+.7*w;ya,yb=y-.75*hh,y+.75*hh
print('headbox',xa,ya,xb,yb,'stem',ss,'opposite',ds)
print('gap',thin_gap(g,[xb+1,ya,ss['x']-1,yb],staff,u));print('detached',thin_gap(g,[ds['x']+2,h['center'][1]-.3*u,h['center'][0]-.6*h['size'][0]-1,h['center'][1]+.3*u],staff,u))
for beam in b['beams']:
    if not any(z['head_id']==185 for a in beam['attacks']for z in a['heads']):continue
    sub=copy.deepcopy(beam)
    for a in sub['attacks']:
        a['heads']=[z for z in a['heads']if z['head_id']!=177];a['head_ids']=[z['head_id']for z in a['heads']]
    sub['attacks']=[a for a in sub['attacks']if a['heads']];print('beam',beam['id'],rails(g,sub,u))
im=g.copy();im[round(ya):round(yb)+1,round(xa):round(xb)+1]=255
print('isolated_stack',stack(im,ss['x'],ss['free_y'],0,u));print('quarter',value(im,h,staff,u,True,'quarter',0))
