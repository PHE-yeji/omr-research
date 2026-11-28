"""Restrict classification to the glyph region before the target head.

The old full-head context is kept as a baseline. Training uses font-generated
images only; real examples remain development evaluation, not training data.
"""
import argparse,json,sys
from pathlib import Path
import cv2,numpy as np
import experiment as base
ROOT=Path(__file__).resolve().parent

def crop_glyph(gray,center,unit):
    x,y=center;xa=round(x-2.4*unit);xb=round(x-.48*unit);ya=round(y-2.2*unit);yb=round(y+2.2*unit)
    canvas=np.full((yb-ya,xb-xa),255,np.uint8)
    lx=max(0,xa);rx=min(gray.shape[1],xb);ty=max(0,ya);by=min(gray.shape[0],yb)
    if rx>lx and by>ty:canvas[ty-ya:by-ya,lx-xa:rx-xa]=gray[ty:by,lx:rx]
    return cv2.resize(canvas,(base.WIDTH,base.HEIGHT),interpolation=cv2.INTER_AREA)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--samples',type=int,default=42000);ap.add_argument('--validation',type=int,default=1800);ap.add_argument('--epochs',type=int,default=10);ap.add_argument('--seed',type=int,default=20261114);ap.add_argument('--out',type=Path,default=ROOT/'focused1');args=ap.parse_args()
    base.crop_head=crop_glyph;base.train(args)
    (args.out/'crop-contract.json').write_text(json.dumps({'left_units':2.4,'right_units':-.48,'vertical_units':2.2,
                                                        'head_context_excluded':True,'source_real_images_used_for_training':False},indent=2))
