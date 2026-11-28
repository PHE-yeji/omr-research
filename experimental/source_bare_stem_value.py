"""Prove bare quarter value by excluding every supported flag at its free end."""
import functools
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from source_backbone_values import stem
from source_clock import head_ink
from sloped_stacks import read as stack
from source_shared_clock import source_dots
from source_competing_staff_shapes import measured_lines
from source_adjacent_whole import templates as body_templates
ROOT=Path(__file__).resolve().parents[1]
@functools.lru_cache(maxsize=16)
def templates(unit,up):
    rows=[]
    for name in ['Bravura.otf','Leland.otf','MScore.otf']:
        for scale in [.7,.75,.8,.85,.9,.95,1,1.05,1.1,1.15]:
            font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*unit*scale))
            for level in [1,2,3,4]:
                ch=chr(0xe240+2*(level-1)+(0 if up else 1));box=font.getbbox(ch,anchor='ls');im=Image.new('L',(200,240),255);ImageDraw.Draw(im).text((50-box[0],60-box[1]),ch,font=font,fill=0,anchor='ls');ink=np.asarray(im)<140;yy,xx=np.where(ink);a=ink[yy.min():yy.max()+1,xx.min():xx.max()+1].astype('float32');rows.append({'font':name,'scale':scale,'level':level,'ink':a,'origin_x':box[0]+int(xx.min())-50})
    return rows
def read(gray,head,staff,u,owned_bodies=None,diagnostics=None):
    if not head_ink(gray,{'head':head},u)['accepted']:return None
    ss=[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None]
    if len(ss)!=1:return None
    s=ss[0];up=s['direction']=='up';rail=stack(gray,s['x'],s['free_y'],0,u)
    if rail['count']:return None
    ruler=measured_lines(gray,head,staff,u)
    if ruler is None:return None
    bank=templates(round(u,1),up);mw=max(t['ink'].shape[1]for t in bank);mh=max(t['ink'].shape[0]for t in bank);x,fy=s['x'],s['free_y'];dxmax=round(.15*u);dymax=round(.3*u);xa=round(x)-dxmax-4;xb=round(x)+mw+dxmax+5;ya=round(fy)-dymax-4 if up else round(fy)-mh-dymax-4;yb=round(fy)+mh+dymax+5 if up else round(fy)+dymax+5
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
    actual=(gray[ya:yb,xa:xb]<140).astype('float32');valid=np.ones_like(actual)
    for p in ruler['proofs']:
        lo,hi=max(0,round(p['y']-.12*u)-ya),min(valid.shape[0],round(p['y']+.12*u)+1-ya)
        if hi>lo:valid[lo:hi]=0
    lo,hi=max(0,round(x-.16*u)-xa),min(valid.shape[1],round(x+.16*u)+1-xa);valid[:,lo:hi]=0
    for body in owned_bodies or []:
        if body['iou']<=.7 or body['kind_margin']<=.12:return None
        matches=[p for p in body_templates(round(u,1))if p['kind']==body['kind']and p['font']==body['font']and p['scale']==body['scale']]
        if len(matches)!=1:return None
        glyph=matches[0]['ink'];hh,ww=glyph.shape;left=body['center'][0]-ww//2;top=body['center'][1]-hh//2
        for gy,gx in zip(*np.where(glyph)):
            py,px=top+int(gy)-ya,left+int(gx)-xa
            if 0<=py<valid.shape[0]and 0<=px<valid.shape[1]:valid[py,px]=0
    actual*=valid;ranks=[]
    for t in bank:
        glyph=t['ink'];h,w=glyph.shape;maximum=0;mass_min=float('inf')
        for dx in range(-dxmax,dxmax+1):
            for dy in range(-dymax,dymax+1):
                left=round(x+t['origin_x'])+dx-xa;top=round(fy)+dy-ya if up else round(fy)-h+1+dy-ya
                if min(left,top)<0 or left+w>actual.shape[1]or top+h>actual.shape[0]:return None
                expected=glyph*valid[top:top+h,left:left+w];mass=float(expected.sum());mass_min=min(mass_min,mass)
                if mass<max(12,.06*u*u,.1*glyph.sum()):return None
                support=float(np.sum(actual[top:top+h,left:left+w]*glyph)/mass);maximum=max(maximum,support)
        ranks.append({k:v for k,v in t.items()if k!='ink'}|{'maximum_source_support':maximum,'minimum_expected_visible_ink':mass_min})
    worst=max(r['maximum_source_support']for r in ranks);dots=source_dots(gray,head,u)
    if diagnostics is not None:diagnostics.update(maximum=worst,scores=ranks)
    if worst>=.4 or dots is None:return None
    return {'type':'quarter','dots':len(dots),'up':up,'stem':s,'beam_level':0,'value_proof':{'all_supported_flags_excluded':True,'maximum_glyph_ink_support':worst,'threshold':.4,'scores':ranks,'actual_ruler_proof':ruler,'single_actual_stem':s,'zero_actual_rail_stack':rail,'source_box':[xa,ya,xb-xa,yb-ya],'both_stem_directions_have_independent_flag_glyph_banks':True,'actual_source_pixels_not_modified':True,'reference_used':False}}
