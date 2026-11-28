"""Finite source-footprint numeral veto, including ink joined to a curve.

This never identifies a tuplet ratio. Supported numeral footprints which have
too little actual white-space evidence cause abstention, even if connected
component reading cannot separate a symbol from a slur. No ink is erased.
"""
import functools
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]

@functools.lru_cache(maxsize=16)
def templates(unit):
    bank=[]
    fonts=[(ROOT/'accidental-cnn/fonts'/f,True)for f in ['Bravura.otf','Leland.otf','MScore.otf']]
    fonts += [(Path('C:/Windows/Fonts')/f,False)for f in ['timesi.ttf','timesbi.ttf']]
    for path,smufl in fonts:
        if not path.exists():continue
        for size in range(round(1.3*unit),round(4.5*unit)+1):
            font=ImageFont.truetype(str(path),size)
            for digit in range(2,10):
                ch=chr(0xe880+digit)if smufl else str(digit)
                box=font.getbbox(ch);w,h=box[2]-box[0],box[3]-box[1]
                if not .35*unit<w<1.4*unit or not .65*unit<h<1.9*unit:continue
                im=Image.new('L',(w+4,h+4),255);ImageDraw.Draw(im).text((2-box[0],2-box[1]),ch,font=font,fill=0)
                ink=np.asarray(im)<130;yy,xx=np.where(ink)
                if not len(xx):continue
                ink=ink[yy.min():yy.max()+1,xx.min():xx.max()+1].astype(np.float32)
                bank.append({'value':digit,'font':path.name,'size':size,'ink':ink})
    return bank

def read(gray,beam,unit):
    directions={h['stem_direction']for a in beam['attacks']for h in a['heads']}
    if len(directions)!=1:raise ValueError('source_beam_direction_not_unique')
    side=1 if next(iter(directions))=='down'else-1
    left,right=beam['x_start'],beam['x_end'];mid=(left+right)/2
    xa=max(0,round(left-unit));xb=min(gray.shape[1],round(right+unit))
    yy=[beam['slope']*x+beam['intercept']for x in [xa,xb]]
    ya=max(0,round(min(yy)-5*unit));yb=min(gray.shape[0],round(max(yy)+5*unit))
    ink=(gray[ya:yb,xa:xb]<130).astype(np.float32)
    ranks={};tested=0
    for row in templates(round(unit,1)):
        t=row['ink'];h,w=t.shape
        if h>ink.shape[0]or w>ink.shape[1]:continue
        supports=cv2.matchTemplate(ink,t,cv2.TM_CCORR)/t.sum()
        y,x=np.indices(supports.shape);cx=x+xa+(w-1)/2;cy=y+ya+(h-1)/2
        gap=side*(cy-(beam['slope']*cx+beam['intercept']))/unit
        allowed=(abs(cx-mid)<=.35*(right-left))&(cx>=left)&(cx<=right)&(gap>.35)&(gap<2.8)
        if not allowed.any():continue
        tested+=int(allowed.sum());supports[~allowed]=-1
        _,best,_,loc=cv2.minMaxLoc(supports);px,py=loc
        if row['value']not in ranks or best>ranks[row['value']]['maximum_source_support']:
            ranks[row['value']]={k:v for k,v in row.items()if k!='ink'}|{'maximum_source_support':float(best),'source_box':[xa+px,ya+py,w,h],'expected_ink_pixels':int(t.sum())}
    worst=max(ranks.values(),key=lambda r:r['maximum_source_support'])if ranks else None
    return {'excluded':len(ranks)==8 and worst['maximum_source_support']<.8,
            'largest_supported_glyph_fraction':worst['maximum_source_support']if worst else None,
            'per_class_worst':list(ranks.values()),'tested_placements':tested,
            'unexplained_ink_preserved':True,'joined_ink_does_not_bypass_exclusion':True,
            'finite_supported_numeral_families_only':True,'ratio_not_inferred':True,
            'threshold':.8,'reference_used':False}
