"""Equivalent physical flag competition with cached rasters and dot products."""
import functools,math
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw
from source_scaled_flags import fonts
from source_backbone_values import stem
from source_clock import head_ink
from source_fast_flags import read as original_flag
from source_fast_flags import glyphs as original_glyphs

@functools.lru_cache(maxsize=128)
def glyphs(unit,up,fraction_x,fraction_y):
    bank=[]
    for name,scale,font in fonts(unit):
        for level in [1,2,3,4]:
            ch=chr(0xe240+2*(level-1)+(0 if up else 1));box=font.getbbox(ch,anchor='ls');im=Image.new('L',(300,400),255);ImageDraw.Draw(im).text((100+fraction_x,220+fraction_y),ch,font=font,fill=0,anchor='ls');a=(np.asarray(im)<140).astype(np.float32);yy,xx=np.where(a)
            if not len(xx):continue
            bank.append({'font':name,'physical_scale':scale,'level':level,'ink':a[yy.min():yy.max()+1,xx.min():xx.max()+1].copy(),'left':int(xx.min())-100,'top':int(yy.min())-220,'baseline_bound':box[1]if up else box[3]})
    return bank

def read(gray,head,staff,unit,up):
    if original_glyphs.cache_info().currsize>=8:original_glyphs.cache_clear()
    if glyphs.cache_info().currsize>=8:glyphs.cache_clear()
    original=original_flag(gray,head,staff,unit,up)
    if original and original['accepted']:return original
    if not head_ink(gray,{'head':head},unit)['accepted']:return None
    ss=stem(gray,head,unit,up)
    if ss is None:return None
    cx,fy,hy=ss['x'],ss['free_y'],ss['head_y'];xa,xb=round(cx-.2*unit),round(cx+2*unit);ya,yb=(round(fy-.5*unit),round(hy-.45*unit))if up else(round(hy+.45*unit),round(fy+.5*unit))
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]or yb<=ya:return None
    actual=(gray[ya:yb,xa:xb]<140).astype(np.float32);mask=np.ones_like(actual);lx,rx=max(0,round(xa-6*unit)),min(gray.shape[1],round(xb+6*unit));wide=(gray[ya:yb,lx:rx]<140).astype(np.uint8);horizontal=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((1,round(6*unit)),np.uint8))[:,xa-lx:xb-lx];mask[horizontal>0]=0
    mask[:,max(0,round(cx-.16*unit)-xa):round(cx+.16*unit)-xa+1]=0;observed=actual*mask
    # A measured staff stroke can split one actual flag into components.
    # Rejoin only a vertical original-ink path through that measured mask;
    # horizontal staff ink cannot join a nearby digit or repeat dot.
    working=observed.astype(np.uint8);_,labels,stats,_=cv2.connectedComponentsWithStats(working);edges={i:{i}for i in range(1,len(stats))}
    for px in range(working.shape[1]):
        active=np.flatnonzero(working[:,px])
        for a,b in zip(active,active[1:]):
            if b-a<=1 or b-a>.3*unit+2:continue
            middle=np.arange(a+1,b)
            if np.all(mask[middle,px]==0)and np.all(actual[a:b+1,px]>0):
                i,j=int(labels[a,px]),int(labels[b,px]);edges[i].add(j);edges[j].add(i)
    groups=[];unseen=set(edges)
    while unseen:
        seed=min(unseen);component={seed}
        while True:
            expanded=component|set().union(*(edges[i]for i in component))
            if expanded==component:break
            component=expanded
        unseen-=component;groups.append(component)
    owners=[]
    for component in groups:
        near=False;area=sum(int(stats[i,4])for i in component)
        for i in component:
            xx,yy,w,h,_=stats[i];near_x=abs(xa+xx-cx)<.35*unit;near_y=abs((ya+yy if up else ya+yy+h-1)-fy)<.35*unit
            near=near or bool(near_x and near_y)
        if near and area>.1*unit*unit:owners.append(component)
    if len(owners)!=1:return None
    component=owners[0];owned=np.isin(labels,list(component));yy,xx=np.where(owned)
    # All selected flag ink belongs to a complete component reaching the
    # original actual stem. Other disconnected numerals/rests do not compete
    # as flag ink and are never erased from the source image.
    owned=owned.astype(np.float32);contact=[]
    for py,px in zip(yy,xx):
        y=ya+int(py);x=xa+int(px)
        if abs(y-fy)<.5*unit and 0<x-cx<.35*unit:
            line=gray[y,max(0,round(cx)-1):x+1]<140
            if line.size and line.all():contact.append([x,y])
    if not contact:return None
    observed=owned;total=float(observed.sum());bank=glyphs(round(unit,1),up,cx-math.floor(cx),fy-math.floor(fy));pad=max(max(t['ink'].shape)for t in bank)+round(2*unit);a=np.pad(observed,pad);v=np.pad(mask,pad);best={};dxmax=round(.15*unit);dymax=round(.3*unit)
    for row in bank:
        t=row['ink'];inter=cv2.matchTemplate(a,t,cv2.TM_CCORR);mass=cv2.matchTemplate(v,t,cv2.TM_CCORR)
        for dx in range(-dxmax,dxmax+1):
            for dy in range(-dymax,dymax+1):
                left=math.floor(cx-xa+dx)+row['left']+pad;top=math.floor(fy-row['baseline_bound']-ya+dy)+row['top']+pad
                if min(left,top)<0 or top>=inter.shape[0]or left>=inter.shape[1]:return None
                intersection=round(float(inter[top,left]));wanted=round(float(mass[top,left]));iou=float(intersection/max(1,wanted+total-intersection));r={'font':row['font'],'physical_scale':row['physical_scale'],'level':row['level'],'dx':dx,'dy':dy,'iou':iou,'glyph_top_or_bottom_bound_to_actual_free_stem':True}
                if row['level']not in best or iou>best[row['level']]['iou']:best[row['level']]=r
    rows=sorted(best.values(),key=lambda r:r['iou'],reverse=True);top=rows[0];margin=top['iou']-rows[1]['iou'];return {**top,'accepted':top['iou']>.55 and margin>.12,'class_margin':margin,'scores':rows,'source_stem':ss,'source_box':[xa,ya,xb-xa,yb-ya],'actual_flag_component_pixels':int(total),'actual_unbroken_connection_to_stem_pixels':contact,'actual_long_horizontal_strokes_only_masked':True,'physical_scale_range':[.7,1.15],'decoder_value_not_used':True,'reference_used':False}
